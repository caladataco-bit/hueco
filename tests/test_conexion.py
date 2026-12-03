"""La conexión con la placa: búsqueda, sondeo, comandos manuales, desenchufe y placa virtual.

Sin hardware: la «placa real» es una placa virtual que se hace pasar por un puerto USB o, en
Mac y Linux, un Arduino de mentira al otro lado de un pseudoterminal (así se usa pyserial de verdad).
"""
from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable

import pytest
import serial

from app.arduino import conexion as modulo
from app.arduino import protocolo as p
from app.arduino import puertos
from app.arduino.conexion import ConexionPlaca, Lectura, PlacaNoDisponible
from app.arduino.placa_virtual import PlacaVirtual

USB = puertos.Puerto("/dev/cu.usbserial-test", "USB2.0-Serial", "CH340 (clon de Arduino)")


class Registro:
    """Oyente que apunta todo lo que cuenta la conexión (desde su hilo)."""

    def __init__(self) -> None:
        self.lecturas: list[Lectura] = []
        self.perdidas: list[str] = []
        self.estados: list[dict] = []
        self._cambio = threading.Condition()

    def _apuntar(self, lista: list, cosa) -> None:
        with self._cambio:
            lista.append(cosa)
            self._cambio.notify_all()

    def lectura(self, lectura: Lectura) -> None:
        self._apuntar(self.lecturas, lectura)

    def sin_senal(self, motivo: str) -> None:
        self._apuntar(self.perdidas, motivo)

    def estado(self, info: dict) -> None:
        self._apuntar(self.estados, info)

    def nota(self, nota: dict) -> None:
        pass

    def esperar(self, condicion: Callable[[], object], timeout: float = 5.0) -> bool:
        limite = time.monotonic() + timeout
        with self._cambio:
            while not condicion():
                restante = limite - time.monotonic()
                if restante <= 0:
                    return False
                self._cambio.wait(min(restante, 0.1))
        return True


class PlacaEnchufable(PlacaVirtual):
    """Placa «de verdad» para los tests: se puede desenchufar, callar o hacer pasar por otra."""

    def __init__(self, saludo: str = "ACK;BOARD=HUECO") -> None:
        super().__init__(semilla=1, vuelta_s=(0.0, 0.01))
        self.saludo = saludo
        self.enchufada = True
        self.muda = False

    def _comprobar(self) -> None:
        if not self.enchufada:
            raise serial.SerialException("device reports readiness to read but returned no data")

    @property
    def in_waiting(self) -> int:
        self._comprobar()
        return PlacaVirtual.in_waiting.fget(self)

    def write(self, datos: bytes) -> int:
        self._comprobar()
        return len(datos) if self.muda else super().write(datos)

    def read(self, size: int = 1) -> bytes:
        self._comprobar()
        return super().read(size)

    def _vuelta_de_loop(self, caracter: str, t: float) -> bytes:
        if caracter == p.SALUDO:
            return (self.saludo + "\r\n").encode()
        return super()._vuelta_de_loop(caracter, t)


@pytest.fixture()
def registro():
    return Registro()


@pytest.fixture()
def crear(registro, monkeypatch):
    """Crea conexiones rápidas (sin esperar al reinicio del Uno) y las para al acabar."""
    monkeypatch.setattr(modulo, "ESCANEO_S", 0.2)
    creadas: list[ConexionPlaca] = []

    def _crear(**opciones) -> ConexionPlaca:
        c = ConexionPlaca(**{"espera_reset_s": 0, "timeout_s": 0.2, "periodo_s": 0.1, "oyente": registro,
                             **opciones})
        creadas.append(c)
        c.arrancar()
        return c

    yield _crear
    for c in creadas:
        c.parar()


def test_modo_virtual_sondea_y_atiende_comandos(registro, crear):
    miradas = []
    c = crear(modo="virtual", listar=lambda: miradas.append(1) or [])
    assert registro.esperar(lambda: len(registro.lecturas) >= 2)
    assert all(lectura.virtual for lectura in registro.lecturas)
    info = c.info()
    assert info["conexion"] == "virtual" and info["virtual"] and not info["en_directo"]

    c.virtual.fijar_distancia(22)  # como el deslizador del admin
    # '2' y '1' se contestan en vueltas distintas de loop(): una lectura puede mezclar el antes
    # y el después (igual que con la placa real). A la siguiente ya cuadra.
    assert registro.esperar(lambda: registro.lecturas[-1].distancia_cm == 22 and registro.lecturas[-1].ocupada)

    assert c.enviar("0").result(3).respuesta == p.Ack("HUECO")
    assert c.enviar("x").result(3).respuesta == p.ErrorPlaca("ERR Unknown")
    assert not c.enviar("\n").result(3).ok
    with pytest.raises(ValueError):
        c.enviar("ñ").result(1)
    assert miradas == []  # en modo virtual nunca se tocan los puertos
    assert any(n["tipo"] == "tx" and n["texto"] == "x" and not n["sondeo"] for n in c.notas())


def test_modo_real_sin_placa_no_inventa_nada(registro, crear):
    c = crear(modo="real", listar=lambda: [])
    assert registro.esperar(lambda: c.info()["conexion"] == "sin_placa")
    time.sleep(0.3)
    assert registro.lecturas == []
    with pytest.raises(PlacaNoDisponible):
        c.enviar("2").result(1)


def test_auto_usa_la_real_y_si_se_desenchufa_pasa_a_la_virtual(registro, crear):
    enchufados = [USB]
    placas: list[PlacaEnchufable] = []

    def abrir(dispositivo: str, baudios: int) -> PlacaEnchufable:
        assert (dispositivo, baudios) == (USB.dispositivo, 9600)
        placas.append(PlacaEnchufable())
        placas[-1].fijar_distancia(25)
        return placas[-1]

    c = crear(modo="auto", listar=lambda: list(enchufados), abrir=abrir)
    assert registro.esperar(lambda: any(not lectura.virtual for lectura in registro.lecturas))
    info = c.info()
    assert info["conexion"] == "real" and info["en_directo"] and info["puerto"]["dispositivo"] == USB.dispositivo
    assert (registro.lecturas[-1].ocupada, registro.lecturas[-1].distancia_cm) == (True, 25)

    # Se desenchufa: la plaza se queda sin dato y entra la virtual, etiquetada como tal
    enchufados.clear()
    placas[-1].enchufada = False
    assert registro.esperar(lambda: registro.perdidas)
    assert registro.esperar(lambda: c.info()["conexion"] == "virtual")
    vistas = len(registro.lecturas)
    assert registro.esperar(lambda: len(registro.lecturas) > vistas)
    assert registro.lecturas[-1].virtual

    # Se vuelve a enchufar: se prueba enseguida y vuelve la real
    enchufados.append(USB)
    assert registro.esperar(lambda: c.info()["conexion"] == "real")
    assert len(placas) == 2


def test_puerto_ocupado_avisa_y_sigue_con_la_virtual(registro, crear):
    def abrir(dispositivo: str, baudios: int):
        raise serial.SerialException("could not open port 'COM3': PermissionError(13, 'Acceso denegado.', None, 5)")

    c = crear(modo="auto", listar=lambda: [puertos.Puerto("COM3", "USB-SERIAL CH340")], abrir=abrir)
    assert registro.esperar(lambda: c.info()["conexion"] == "virtual")
    info = c.info()
    assert info["puertos"][0]["estado"] == "ocupado"
    assert "Monitor Serie" in info["aviso"]


def test_otra_placa_no_se_confunde_con_hueco(registro, crear):
    c = crear(modo="real", listar=lambda: [USB], abrir=lambda d, b: PlacaEnchufable(saludo="ACK;BOARD=OTRA"))
    assert registro.esperar(lambda: c.info()["conexion"] == "sin_placa")
    assert c.info()["puertos"][0]["estado"] == "otra_placa"
    assert registro.lecturas == []


def test_si_deja_de_contestar_la_plaza_queda_sin_dato_sin_reconectar(registro, crear, monkeypatch):
    monkeypatch.setattr(modulo, "SIN_RESPUESTA_S", 0.5)
    placa = PlacaEnchufable()
    aperturas = []
    c = crear(modo="real", listar=lambda: [USB], abrir=lambda d, b: aperturas.append(d) or placa)
    assert registro.esperar(lambda: registro.lecturas)
    placa.muda = True
    assert registro.esperar(lambda: registro.perdidas)
    info = c.info()
    assert info["sin_senal"] and not info["en_directo"] and info["conexion"] == "real"
    vistas = len(registro.lecturas)
    placa.muda = False
    assert registro.esperar(lambda: len(registro.lecturas) > vistas)
    assert registro.esperar(lambda: not c.info()["sin_senal"])
    assert aperturas == [USB.dispositivo]  # un silencio no provoca reconexiones


class ArduinoPty:
    """Un Arduino de mentira al otro lado de un pseudoterminal: contesta como el sketch."""

    def __init__(self) -> None:
        self.maestro, self._esclavo = os.openpty()
        self.ruta = os.ttyname(self._esclavo)
        self.recibidos: list[str] = []
        self.solapes = 0  # veces que llegaron dos comandos juntos (no debería pasar nunca)
        self._vivo = True
        self._hilo = threading.Thread(target=self._loop, daemon=True)
        self._hilo.start()

    def _loop(self) -> None:
        import select

        respuestas = {"0": "ACK;BOARD=HUECO", "1": "DIST_CM:23", "2": "OCUPADA:1"}
        while self._vivo:
            try:
                if not select.select([self.maestro], [], [], 0.05)[0]:
                    continue
                datos = os.read(self.maestro, 64)
            except OSError:
                return
            self.solapes += len(datos) > 1
            for byte in datos:
                caracter = chr(byte)
                self.recibidos.append(caracter)
                time.sleep(0.02)  # una vuelta de loop()
                if caracter not in "\r\n":
                    os.write(self.maestro, (respuestas.get(caracter, "ERR Unknown") + "\r\n").encode())

    def desenchufar(self) -> None:
        self._vivo = False
        self._hilo.join(1)
        os.close(self.maestro)

    def cerrar(self) -> None:
        if self._vivo:
            self.desenchufar()
        os.close(self._esclavo)


@pytest.mark.skipif(os.name != "posix", reason="los pseudoterminales son cosa de Mac y Linux")
def test_placa_por_un_pseudoterminal_con_pyserial_de_verdad(registro, crear):
    arduino = ArduinoPty()
    try:
        c = crear(modo="real", listar=lambda: [puertos.Puerto(arduino.ruta, "pseudoterminal")], abrir=puertos.abrir)
        assert registro.esperar(lambda: len(registro.lecturas) >= 3)
        assert c.info()["en_directo"] and not registro.lecturas[-1].virtual
        assert (registro.lecturas[-1].ocupada, registro.lecturas[-1].distancia_cm) == (True, 23)
        assert c.enviar("x").result(3).linea == "ERR Unknown"
        # Primero el saludo y luego '2' → '1' → '2' → '1'…, nunca dos comandos a la vez
        assert arduino.recibidos[0] == "0"
        assert "".join(arduino.recibidos[1:5]) == "2121"
        assert arduino.solapes == 0

        arduino.desenchufar()
        assert registro.esperar(lambda: registro.perdidas)
        assert registro.esperar(lambda: c.info()["conexion"] in ("buscando", "sin_placa"))
    finally:
        arduino.cerrar()
