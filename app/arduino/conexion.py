"""Conexión con la placa: un hilo que es el ÚNICO dueño del puerto serie.

Lo que hace, en bucle:
  1. Busca la placa. Prueba los puertos USB-serie (o solo el de SERIAL_PUERTO). Al abrir uno, el
     Uno se reinicia: espera ~2 s, vacía lo que haya llegado y manda '0'. Solo si contesta
     «ACK;BOARD=HUECO» la da por conectada.
  2. Sondea. Cada POLLING_MS manda '2' (¿ocupada?) y, con su respuesta ya recibida, '1'
     (distancia). Nunca hay dos comandos en vuelo. Entre una vuelta y otra atiende los comandos
     que se manden a mano desde el admin.
  3. Si la placa se desenchufa (error del puerto), cierra y vuelve a buscar. Un simple retraso no
     provoca una reconexión: si deja de contestar unos segundos, la plaza queda «sin dato» hasta
     que vuelva a contestar.
Sin placa (modo «auto») usa la placa virtual, con el mismo código, y sigue vigilando por si se
enchufa una de verdad. Los puertos que ya fallaron no se reprueban enseguida (para no reiniciar
otras placas cada dos segundos), salvo que se desenchufen y se vuelvan a enchufar.

Este módulo no sabe nada de la web: avisa de lo que pasa a un «oyente», siempre desde este hilo.
app/arduino/servicio.py hace de puente con la web.
"""
from __future__ import annotations

import logging
import queue
import threading
import time
from collections import deque
from collections.abc import Callable
from concurrent.futures import Future
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any, Protocol

import serial

from ..reloj import ahora, iso
from . import protocolo as p
from . import puertos
from .canal import Canal, Intercambio, Nota
from .placa_virtual import PlacaVirtual

log = logging.getLogger("hueco.placa")

MODOS = ("auto", "real", "virtual")
ESCANEO_S = 2.0           # sin placa real: cada cuánto se miran los puertos
SIN_RESPUESTA_S = 5.0     # tanto tiempo sin respuestas válidas → la plaza queda «sin dato»
SALUDO_TIMEOUT_S = 1.0    # el primer saludo tras el reinicio puede tardar algo más
SALUDO_PAUSA_S = 1.2      # silencio entre saludos (ver Canal.saludar)
# Tras un fallo, cuándo se vuelve a probar ese puerto (en segundos)
REINTENTO_S = {"ocupado": 3, "no_existe": 2, "permiso": 30, "error": 10, "no_responde": 60, "otra_placa": 120}

VIRTUAL = puertos.Puerto("virtual", "Placa virtual: imita el sketch con datos simulados", candidato=False)


class PlacaNoDisponible(Exception):
    """No hay ninguna placa (ni real ni virtual) con la que hablar."""


@dataclass(frozen=True)
class Lectura:
    """Una vuelta del sondeo: lo que dijo la placa."""

    ocupada: bool               # OCUPADA: lo decide el Arduino, la web no lo recalcula
    distancia_cm: int | None    # DIST_CM, solo como dato (0 = sin eco; None = no llegó)
    virtual: bool
    momento: datetime

    def a_dict(self) -> dict[str, Any]:
        return {"ocupada": self.ocupada, "distancia_cm": self.distancia_cm,
                "sin_eco": self.distancia_cm == 0, "virtual": self.virtual, "ts": iso(self.momento)}


class Oyente(Protocol):
    """A quién se avisa de lo que pasa (las llamadas llegan desde el hilo de la placa)."""

    def lectura(self, lectura: Lectura) -> None: ...
    def sin_senal(self, motivo: str) -> None: ...
    def estado(self, info: dict[str, Any]) -> None: ...
    def nota(self, nota: dict[str, Any]) -> None: ...


class _Mudo:
    def lectura(self, lectura: Lectura) -> None: ...
    def sin_senal(self, motivo: str) -> None: ...
    def estado(self, info: dict[str, Any]) -> None: ...
    def nota(self, nota: dict[str, Any]) -> None: ...


class ConexionPlaca:
    def __init__(self, *, modo: str = "auto", puerto: str = "", baudios: int = 9600,
                 espera_reset_s: float = 2.0, timeout_s: float = 0.5, periodo_s: float = 0.5,
                 umbral_cm: int = 40, oyente: Oyente | None = None,
                 listar: Callable[[], list[puertos.Puerto]] = puertos.candidatos,
                 abrir: Callable[[str, int], Any] = puertos.abrir) -> None:
        if modo not in MODOS:
            raise ValueError(f"PLACA_MODO tiene que ser uno de estos: {', '.join(MODOS)}")
        self.modo = modo
        self._puerto_fijo = puerto.strip()
        self._baudios, self._espera_reset_s = baudios, espera_reset_s
        self._timeout_s, self._periodo_s = timeout_s, periodo_s
        self._oyente: Oyente = oyente or _Mudo()
        self._listar, self._abrir = listar, abrir
        self.virtual = PlacaVirtual(umbral_cm=umbral_cm)  # se usa cuando no hay placa real

        self._parar = threading.Event()
        self._despertar = threading.Event()
        self._manuales: queue.Queue[tuple[str, Future[Intercambio]]] = queue.Queue(maxsize=20)
        self._hilo: threading.Thread | None = None
        self._notas: deque[dict[str, Any]] = deque(maxlen=600)
        self._cerrojo_notas = threading.Lock()
        self._numero_nota = 0

        # Estado de la conexión: solo lo cambia el hilo de la placa
        self._canal: Canal | None = None
        self._actual: puertos.Puerto | None = None
        self._conexion = "buscando"      # buscando · real · virtual · sin_placa
        self._probando: puertos.Puerto | None = None
        self._desde: datetime | None = None
        self._sin_senal = False
        self._ultima_respuesta = 0.0
        self._ultima_lectura: Lectura | None = None
        self._vistos: dict[str, puertos.Puerto] = {}
        self._descartados: dict[str, tuple[str, str, float]] = {}  # dispositivo → (motivo, aviso, reintentar_en)
        self._info: dict[str, Any] = {}
        self._rehacer_info(avisar=False)

    # ---------- Desde fuera (cualquier hilo) ----------
    def arrancar(self) -> None:
        if self._hilo is not None and self._hilo.is_alive():
            return
        self._parar.clear()
        self._hilo = threading.Thread(target=self._bucle, name="placa-serie", daemon=True)
        self._hilo.start()

    def parar(self, espera_s: float = 5.0) -> None:
        self._parar.set()
        self._despertar.set()
        if self._hilo is not None:
            self._hilo.join(espera_s)

    def enviar(self, comando: str) -> Future[Intercambio]:
        """Pone un comando manual en cola; se manda entre dos vueltas del sondeo."""
        futuro: Future[Intercambio] = Future()
        if not p.comando_valido(comando):
            futuro.set_exception(ValueError("Escribe un solo carácter (sin tildes ni ñ)."))
        elif self._canal is None:
            futuro.set_exception(PlacaNoDisponible("No hay ninguna placa conectada."))
        else:
            try:
                self._manuales.put_nowait((comando, futuro))
                self._despertar.set()
            except queue.Full:
                futuro.set_exception(PlacaNoDisponible("Hay demasiados comandos esperando: prueba en un momento."))
        return futuro

    def buscar_ahora(self) -> None:
        """Olvida los puertos que fallaron, para volver a probarlos en la siguiente búsqueda."""
        self._descartados = {}
        self._despertar.set()

    def info(self) -> dict[str, Any]:
        """Foto del estado de la conexión."""
        info = dict(self._info)
        lectura = self._ultima_lectura
        info["ultima_lectura"] = None if lectura is None else lectura.a_dict()
        info["sin_respuesta_s"] = (round(time.monotonic() - self._ultima_respuesta, 1)
                                   if self._canal is not None else None)
        return info

    def notas(self) -> list[dict[str, Any]]:
        """Las últimas líneas del log serie (para el panel del Arduino)."""
        with self._cerrojo_notas:
            return list(self._notas)

    # ---------- El hilo ----------
    def _bucle(self) -> None:
        log.info("Placa: modo %s%s", self.modo, f", puerto {self._puerto_fijo}" if self._puerto_fijo else "")
        while not self._parar.is_set():
            try:
                if self._canal is None:
                    self._conectar()
                if self._canal is not None:
                    self._sesion()
                else:
                    self._parar.wait(ESCANEO_S)
            except Exception:
                log.exception("Fallo inesperado con la placa: se reintenta en 5 s")
                self._cerrar_canal()
                self._parar.wait(5.0)
        self._cerrar_canal()
        self._fallar_manuales("La web se está cerrando.")

    def _conectar(self) -> None:
        """Busca una placa real y, si no la hay (y el modo lo permite), usa la virtual."""
        if self.modo != "virtual":
            encontrada = self._buscar_real()
            if encontrada is not None:
                self._usar(*encontrada)
                return
        if self.modo != "real" and not self._parar.is_set():
            self.virtual.reiniciar()
            canal = Canal(self.virtual, self._timeout_s, self._guardar_nota, VIRTUAL.dispositivo)
            canal.saludar(intentos=1)  # el mismo saludo que con la placa de verdad
            self._usar(canal, VIRTUAL)
        elif self._conexion != "sin_placa":
            self._conexion = "sin_placa"
            self._rehacer_info()

    def _sesion(self) -> None:
        """Sondea la placa conectada hasta que se desenchufe, se pida parar o, si es la virtual,
        aparezca una placa de verdad."""
        proximo_escaneo = time.monotonic() + ESCANEO_S
        while not self._parar.is_set() and self._canal is not None:
            inicio = time.monotonic()
            try:
                self._atender_manuales()
                self._sondear()
                if self._actual is VIRTUAL and self.modo == "auto" and inicio >= proximo_escaneo:
                    proximo_escaneo = inicio + ESCANEO_S
                    if (encontrada := self._buscar_real()) is not None:
                        self._cerrar_canal()
                        self._usar(*encontrada)
                        return
                self._esperar_turno(inicio + self._periodo_s)
            except (serial.SerialException, OSError) as error:
                self._desconectada(error)
                return

    def _sondear(self) -> None:
        """Una vuelta: '2' (¿ocupada?) y, con su respuesta ya recibida, '1' (distancia)."""
        canal = self._canal
        assert canal is not None
        ocupacion = canal.preguntar(p.OCUPACION, sondeo=True)
        distancia = canal.preguntar(p.DISTANCIA, sondeo=True)
        ahora_m = time.monotonic()
        if isinstance(ocupacion.respuesta, p.Ocupacion):
            cm = distancia.respuesta.cm if isinstance(distancia.respuesta, p.Distancia) else None
            lectura = Lectura(ocupacion.respuesta.ocupada, cm, self._actual is VIRTUAL, ahora())
            self._ultima_respuesta, self._ultima_lectura = ahora_m, lectura
            if self._sin_senal:
                self._sin_senal = False
                log.info("La placa vuelve a contestar")
                self._nota("info", "La placa vuelve a contestar")
                self._rehacer_info()
            self._oyente.lectura(lectura)
        elif not self._sin_senal and ahora_m - self._ultima_respuesta > SIN_RESPUESTA_S:
            self._sin_senal = True
            log.warning("La placa no contesta desde hace %.0f s: la plaza queda «sin dato»", SIN_RESPUESTA_S)
            self._nota("aviso", f"La placa no contesta desde hace {SIN_RESPUESTA_S:.0f} s: "
                                "la plaza queda «sin dato» hasta que vuelva a contestar")
            self._oyente.sin_senal("la placa no contesta")
            self._rehacer_info()

    def _esperar_turno(self, hasta: float) -> None:
        """Espera a la siguiente vuelta del sondeo atendiendo, mientras, los comandos manuales."""
        while not self._parar.is_set():
            restante = hasta - time.monotonic()
            if restante <= 0:
                return
            if self._despertar.wait(restante):
                self._despertar.clear()
                self._atender_manuales()

    def _atender_manuales(self) -> None:
        while self._canal is not None:
            try:
                comando, futuro = self._manuales.get_nowait()
            except queue.Empty:
                return
            if not futuro.set_running_or_notify_cancel():  # quien lo pidió ya no espera
                continue
            try:
                futuro.set_result(self._canal.preguntar(comando))
            except BaseException as error:
                futuro.set_exception(error)
                raise

    def _fallar_manuales(self, motivo: str) -> None:
        while True:
            try:
                _, futuro = self._manuales.get_nowait()
            except queue.Empty:
                return
            if futuro.set_running_or_notify_cancel():
                futuro.set_exception(PlacaNoDisponible(motivo))

    # ---------- Buscar y probar puertos ----------
    def _buscar_real(self) -> tuple[Canal, puertos.Puerto] | None:
        for puerto in self._puertos_a_probar():
            if self._parar.is_set():
                return None
            self._probando = puerto
            self._rehacer_info()
            try:
                canal = self._probar(puerto)
            finally:
                self._probando = None
            if canal is not None:
                return canal, puerto
            self._rehacer_info()
        return None

    def _puertos_a_probar(self) -> list[puertos.Puerto]:
        try:
            lista = self._listar()
        except Exception:
            log.exception("No se pudo listar los puertos serie")
            lista = []
        if self._puerto_fijo:
            conocido = next((x for x in lista if x.dispositivo == self._puerto_fijo), None)
            lista = [conocido or puertos.Puerto(self._puerto_fijo, "el de SERIAL_PUERTO (.env)")]
        vistos = {x.dispositivo: x for x in lista}
        if vistos.keys() != self._vistos.keys():
            self._vistos = vistos
            # Lo que ya no está enchufado se olvida: si vuelve a aparecer, se prueba enseguida
            self._descartados = {d: v for d, v in self._descartados.items() if d in vistos}
            self._rehacer_info()
        ahora_m = time.monotonic()
        return [x for x in lista if self._descartados.get(x.dispositivo, ("", "", 0.0))[2] <= ahora_m]

    def _probar(self, puerto: puertos.Puerto) -> Canal | None:
        """Abre el puerto, espera al reinicio del Uno y saluda. Devuelve el canal si es HUECO."""
        self._nota("info", f"Probando {puerto.dispositivo} ({puerto.descripcion})…")
        try:
            abierto = self._abrir(puerto.dispositivo, self._baudios)
        except (serial.SerialException, OSError, ValueError) as error:
            fallo = puertos.explicar(error)
            self._descartar(puerto, fallo.motivo, fallo.aviso)
            return None
        canal = Canal(abierto, self._timeout_s, self._guardar_nota, puerto.dispositivo)
        try:
            # Al abrir el puerto, el Uno se reinicia: hay que dejar que arranque el sketch
            if self._parar.wait(self._espera_reset_s):
                canal.cerrar()
                return None
            saludo = canal.saludar(intentos=2, timeout_s=max(SALUDO_TIMEOUT_S, self._timeout_s),
                                   pausa_s=SALUDO_PAUSA_S, esperar=self._parar.wait)
        except (serial.SerialException, OSError) as error:
            canal.cerrar()
            self._descartar(puerto, "error", f"Falló al hablar con el puerto ({error}).")
            return None
        if isinstance(saludo.respuesta, p.Ack) and saludo.respuesta.es_hueco:
            self._descartados.pop(puerto.dispositivo, None)
            return canal
        canal.cerrar()
        if isinstance(saludo.respuesta, p.Ack):
            self._descartar(puerto, "otra_placa", f"Contesta «{saludo.linea}»: es otra placa, no HUECO.")
        else:
            self._descartar(puerto, "no_responde",
                            "No contesta al saludo «0». ¿Tiene cargado el sketch hueco.ino? Si la placa "
                            "tarda en arrancar, sube SERIAL_ESPERA_RESET_S en .env.")
        return None

    def _descartar(self, puerto: puertos.Puerto, motivo: str, aviso: str) -> None:
        anterior = self._descartados.get(puerto.dispositivo)
        self._descartados[puerto.dispositivo] = (motivo, aviso, time.monotonic() + REINTENTO_S[motivo])
        if anterior is None or anterior[0] != motivo:  # solo se avisa la primera vez, para no llenar el log
            nivel = logging.INFO if motivo in ("no_responde", "otra_placa") else logging.WARNING
            log.log(nivel, "Puerto %s: %s", puerto.dispositivo, aviso)
            self._nota("aviso", f"{puerto.dispositivo}: {aviso}")

    # ---------- Cambios de conexión ----------
    def _usar(self, canal: Canal, puerto: puertos.Puerto) -> None:
        self._canal, self._actual = canal, puerto
        self._ultima_respuesta, self._ultima_lectura = time.monotonic(), None
        self._sin_senal = False
        self._desde = ahora()
        if puerto is VIRTUAL:
            self._conexion = "virtual"
            log.info("Sin placa real: se usa la placa VIRTUAL (datos simulados)")
            self._nota("info", "Placa VIRTUAL conectada: imita el sketch con datos simulados")
        else:
            self._conexion = "real"
            log.info("Placa HUECO conectada en %s (%s)", puerto.dispositivo, puerto.descripcion)
            self._nota("info", f"Placa HUECO conectada en {puerto.dispositivo}: saludo OK (ACK;BOARD=HUECO)")
        self._rehacer_info()

    def _desconectada(self, error: BaseException) -> None:
        dispositivo = self._actual.dispositivo if self._actual else "?"
        log.warning("Se ha perdido la placa en %s: ¿se ha desenchufado? (%s)", dispositivo, error)
        self._nota("error", f"Se ha perdido la placa en {dispositivo}: ¿se ha desenchufado?")
        self._cerrar_canal()
        self._fallar_manuales("Se ha perdido la conexión con la placa.")
        self._oyente.sin_senal("placa desconectada")
        self._conexion = "buscando"
        self._rehacer_info()

    def _cerrar_canal(self) -> None:
        if self._canal is not None:
            self._canal.cerrar()
        self._canal, self._actual, self._desde = None, None, None

    # ---------- Avisos ----------
    def _rehacer_info(self, avisar: bool = True) -> None:
        """Rehace la foto del estado y avisa al oyente (solo cuando cambia algo de la conexión)."""
        actual = self._actual
        lista = []
        for dispositivo, puerto in self._vistos.items():
            motivo, aviso, _ = self._descartados.get(dispositivo, ("", "", 0.0))
            if actual is not None and actual.dispositivo == dispositivo:
                estado = "conectada"
            elif self._probando is not None and self._probando.dispositivo == dispositivo:
                estado = "probando"
            else:
                estado = motivo or "sin_probar"
            lista.append({**puerto.a_dict(), "estado": estado, "aviso": aviso or None})
        avisos = [aviso for motivo, aviso, _ in self._descartados.values()]
        self._info = {
            "modo": self.modo,
            "conexion": self._conexion,
            "virtual": actual is VIRTUAL,
            "en_directo": self._conexion == "real" and not self._sin_senal,
            "sin_senal": self._sin_senal,
            "puerto": None if actual is None else actual.a_dict(),
            "puerto_configurado": self._puerto_fijo or None,
            "desde": iso(self._desde),
            "probando": None if self._probando is None else self._probando.dispositivo,
            "puertos": lista,
            "aviso": avisos[0] if avisos and self._conexion != "real" else None,
        }
        if avisar:
            self._oyente.estado(self.info())

    def _nota(self, tipo: str, texto: str) -> None:
        self._guardar_nota(Nota(tipo, texto))

    def _guardar_nota(self, nota: Nota) -> None:
        with self._cerrojo_notas:
            self._numero_nota += 1
            entrada = {"n": self._numero_nota, "ts": iso(ahora()), **asdict(nota)}
            if entrada["ms"] is not None:
                entrada["ms"] = round(entrada["ms"])
            self._notas.append(entrada)
        self._oyente.nota(entrada)
