"""El canal: un comando cada vez, esperando su respuesta y descartando lo que no toca."""
from __future__ import annotations

import time

import pytest

from app.arduino import protocolo as p
from app.arduino.canal import Canal, Nota


class PuertoGuionado:
    """Puerto de mentira: a cada comando contesta lo que diga el guion (en orden)."""

    def __init__(self, guion: dict[bytes, list[bytes]] | None = None, ruido: bytes = b"") -> None:
        self.guion = {k: list(v) for k, v in (guion or {}).items()}
        self.enviados: list[bytes] = []
        self._salida = bytearray(ruido)

    @property
    def in_waiting(self) -> int:
        return len(self._salida)

    def write(self, datos: bytes) -> int:
        self.enviados.append(datos)
        if self.guion.get(datos):
            self._salida += self.guion[datos].pop(0)
        return len(datos)

    def read(self, size: int = 1) -> bytes:
        if not self._salida:
            time.sleep(0.005)
            return b""
        datos = bytes(self._salida[:size])
        del self._salida[:size]
        return datos

    def close(self) -> None:
        pass


def crear(guion=None, ruido=b"", notas: list[Nota] | None = None) -> tuple[PuertoGuionado, Canal]:
    puerto = PuertoGuionado(guion, ruido)
    return puerto, Canal(puerto, timeout_s=0.1, anotar=None if notas is None else notas.append)


def test_manda_un_caracter_sin_salto_de_linea_y_espera_su_respuesta():
    puerto, canal = crear({b"2": [b"OCUPADA:1\r\n"], b"1": [b"DIST_CM:23\r\n"]})
    assert canal.preguntar("2").respuesta == p.Ocupacion(True)
    assert canal.preguntar("1").respuesta == p.Distancia(23)
    assert puerto.enviados == [b"2", b"1"]


def test_descarta_una_respuesta_que_llega_tarde():
    # La respuesta al '2' de antes llega cuando ya se ha mandado el '1'
    _, canal = crear({b"1": [b"OCUPADA:1\r\nDIST_CM:23\r\n"]})
    intercambio = canal.preguntar("1")
    assert intercambio.respuesta == p.Distancia(23)
    assert intercambio.descartadas == ("OCUPADA:1",)


def test_vacia_lo_que_llego_sin_pedirlo_antes_de_preguntar():
    notas: list[Nota] = []
    _, canal = crear({b"2": [b"OCUPADA:0\r\n"]}, ruido=b"\x00\xff basura\r\nOCUP", notas=notas)
    assert canal.preguntar("2").respuesta == p.Ocupacion(False)
    descartadas = [n.texto for n in notas if n.tipo == "descartada"]
    assert len(descartadas) == 2 and descartadas[1] == "OCUP"
    assert [n.tipo for n in notas][-2:] == ["tx", "rx"]


def test_ignora_lineas_vacias_y_descarta_las_mal_formadas():
    _, canal = crear({b"1": [b"\r\n\r\nDIST_CM:abc\r\nDIST_CM:31\r\n"]})
    intercambio = canal.preguntar("1")
    assert intercambio.respuesta == p.Distancia(31)
    assert intercambio.descartadas == ("DIST_CM:abc",)


def test_sin_respuesta_espera_como_mucho_el_timeout():
    _, canal = crear()
    inicio = time.monotonic()
    intercambio = canal.preguntar("2")
    assert not intercambio.ok and intercambio.descripcion == "sin respuesta"
    assert 0.09 <= time.monotonic() - inicio < 0.5


def test_el_salto_de_linea_no_espera_respuesta():
    puerto, canal = crear()
    inicio = time.monotonic()
    intercambio = canal.preguntar("\n")
    assert not intercambio.ok and time.monotonic() - inicio < 0.05
    assert puerto.enviados == [b"\n"] and "ignora" in intercambio.descripcion


def test_err_unknown():
    _, canal = crear({b"x": [b"ERR Unknown\r\n"], b"2": [b"ERR Unknown\r\n"]})
    assert canal.preguntar("x").respuesta == p.ErrorPlaca("ERR Unknown")
    # A un '2' le toca OCUPADA: un ERR no vale como respuesta (se anota y se descarta)
    intercambio = canal.preguntar("2")
    assert not intercambio.ok and intercambio.descartadas == ("ERR Unknown",)


def test_el_saludo_se_repite_si_la_placa_aun_arranca():
    puerto, canal = crear({b"0": [b"", b"ACK;BOARD=HUECO\r\n"]})
    intercambio = canal.saludar(intentos=2, timeout_s=0.05, pausa_s=0)
    assert intercambio.respuesta == p.Ack("HUECO")
    assert puerto.enviados == [b"0", b"0"]


def test_el_saludo_no_insiste_si_contesta_otra_cosa():
    puerto, canal = crear({b"0": [b"ERR Unknown\r\n"]})
    assert not canal.saludar(intentos=3, timeout_s=0.05, pausa_s=0).ok
    assert puerto.enviados == [b"0"]


def test_rechaza_comandos_que_no_son_un_caracter():
    puerto, canal = crear()
    for malo in ("", "12", "ñ"):
        with pytest.raises(ValueError):
            canal.preguntar(malo)
    assert puerto.enviados == []
