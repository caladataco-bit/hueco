"""Parser del protocolo serie, con respuestas de ejemplo (sin placa)."""
from __future__ import annotations

import pytest

from app.arduino.protocolo import (Ack, Distancia, ErrorPlaca, LineaRara, Ocupacion, codificar, describir,
                                   espera_respuesta, parsear, responde_a)


@pytest.mark.parametrize("linea, esperado", [
    # Lo que contesta el sketch, tal cual llega por el puerto (con \r\n)
    (b"ACK;BOARD=HUECO\r\n", Ack("HUECO")),
    (b"DIST_CM:23\r\n", Distancia(23)),
    (b"DIST_CM:0\r\n", Distancia(0)),          # sin eco
    (b"DIST_CM:515\r\n", Distancia(515)),      # máximo con timeout de 30 ms
    (b"OCUPADA:1\r\n", Ocupacion(True)),
    (b"OCUPADA:0\r\n", Ocupacion(False)),
    (b"ERR Unknown\r\n", ErrorPlaca("ERR Unknown")),
    # Variantes de fin de línea y espacios
    ("OCUPADA:1", Ocupacion(True)),
    (b"DIST_CM:7\n", Distancia(7)),
    (b"  ACK;BOARD=HUECO  \r\n", Ack("HUECO")),
    # Otra placa que también saluda: no es HUECO
    (b"ACK;BOARD=OTRA\r\n", Ack("OTRA")),
])
def test_respuestas_validas(linea, esperado):
    assert parsear(linea) == esperado


@pytest.mark.parametrize("linea", [b"", b"\r\n", b"   \n", ""])
def test_lineas_vacias_se_ignoran(linea):
    assert parsear(linea) is None


@pytest.mark.parametrize("linea, motivo", [
    (b"DIST_CM:\r\n", "formato desconocido"),
    (b"DIST_CM:abc\r\n", "formato desconocido"),
    (b"DIST_CM:-5\r\n", "distancia fuera de rango"),
    (b"DIST_CM:99999\r\n", "distancia fuera de rango"),
    (b"DIST_CM: 23\r\n", "formato desconocido"),
    (b"OCUPADA:2\r\n", "OCUPADA solo puede ser 0 o 1"),
    (b"OCUPADA:\r\n", "formato desconocido"),
    (b"ocupada:1\r\n", "formato desconocido"),
    (b"ACK;BOARD=\r\n", "formato desconocido"),
    (b"DIST_C\r\n", "formato desconocido"),            # línea cortada
    (b"\x00\xffDIST_CM:12\r\n", "formato desconocido"),  # ruido al reiniciarse la placa
    (b"hola\r\n", "formato desconocido"),
])
def test_lineas_mal_formadas(linea, motivo):
    respuesta = parsear(linea)
    assert isinstance(respuesta, LineaRara)
    assert respuesta.motivo == motivo


def test_saludo_distingue_hueco_de_otra_placa():
    assert parsear("ACK;BOARD=HUECO").es_hueco
    assert not parsear("ACK;BOARD=OTRA").es_hueco


def test_cada_comando_con_su_respuesta():
    assert responde_a("0", Ack("HUECO"))
    assert responde_a("1", Distancia(10))
    assert responde_a("2", Ocupacion(True))
    assert responde_a("x", ErrorPlaca("ERR Unknown"))
    # Una respuesta que llega tarde (la del comando anterior) no vale para el siguiente
    assert not responde_a("1", Ocupacion(True))
    assert not responde_a("2", Distancia(10))
    assert not responde_a("2", ErrorPlaca("ERR Unknown"))
    assert not responde_a("1", None)


def test_codificar_un_solo_caracter_sin_salto_de_linea():
    assert codificar("2") == b"2"
    assert codificar("x") == b"x"
    for malo in ("", "12", "\n2", "ñ"):
        with pytest.raises(ValueError):
            codificar(malo)
    assert not espera_respuesta("\n") and not espera_respuesta("\r") and espera_respuesta("x")


def test_descripciones_para_el_log():
    assert describir(Ocupacion(True)) == "ocupada: sí (hay coche)"
    assert describir(Distancia(0)) == "distancia: sin eco (0)"
    assert "no es HUECO" in describir(Ack("OTRA"))
    assert describir(None) == "sin respuesta"
