"""La placa virtual imita el sketch: mismo protocolo y misma lógica de los LED."""
from __future__ import annotations

import random
import time

import pytest

from app.arduino import protocolo as p
from app.arduino.canal import Canal
from app.arduino.placa_virtual import PatronAutomatico, PlacaVirtual, decidir_como_el_sketch


@pytest.mark.parametrize("distancia, ultima_valida, ocupada", [
    (20, 999, True),    # coche encima
    (39, 999, True),
    (40, 999, False),   # justo en el umbral: libre (el sketch usa d < 40)
    (200, 999, False),  # el techo
    (0, 10, True),      # sin eco, pero lo último era < 15 cm: el coche está pegado
    (0, 20, False),     # sin eco y lo último estaba lejos
    (350, 10, True),    # fuera de rango cuenta como sin eco
    (0, 999, False),    # recién encendida y sin eco: libre
])
def test_decide_como_el_sketch(distancia, ultima_valida, ocupada):
    assert decidir_como_el_sketch(distancia, ultima_valida, 40)[0] is ocupada


def test_la_ultima_valida_solo_cambia_con_lecturas_validas():
    assert decidir_como_el_sketch(12, 999, 40) == (True, 12)
    assert decidir_como_el_sketch(0, 12, 40) == (True, 12)
    assert decidir_como_el_sketch(300, 12, 40) == (True, 12)


def crear() -> tuple[PlacaVirtual, Canal]:
    placa = PlacaVirtual(semilla=1, vuelta_s=(0.0, 0.0))
    return placa, Canal(placa, timeout_s=0.3)


def test_contesta_igual_que_el_sketch():
    placa, canal = crear()
    assert canal.preguntar("0").respuesta == p.Ack("HUECO")
    placa.fijar_distancia(20)
    assert canal.preguntar("2").respuesta == p.Ocupacion(True)
    assert canal.preguntar("1").respuesta == p.Distancia(20)
    placa.fijar_distancia(180)
    assert canal.preguntar("2").respuesta == p.Ocupacion(False)
    assert canal.preguntar("x").respuesta == p.ErrorPlaca("ERR Unknown")
    assert not canal.preguntar("\n").ok
    assert placa.in_waiting == 0  # el salto de línea no tiene respuesta


def test_sin_eco_con_el_coche_pegado_sigue_ocupada():
    placa, canal = crear()
    placa.fijar_distancia(8)
    assert canal.preguntar("2").respuesta == p.Ocupacion(True)
    placa.fijar_distancia(0)  # tan pegado que no hay eco
    assert canal.preguntar("2").respuesta == p.Ocupacion(True)
    assert canal.preguntar("1").respuesta == p.Distancia(0)


def test_lee_un_caracter_por_vuelta_de_loop():
    placa = PlacaVirtual(semilla=1, vuelta_s=(0.12, 0.12))
    placa.fijar_distancia(25)
    placa.write(b"21")  # dos de golpe (la web nunca lo hace): el sketch los atiende de uno en uno
    (t1, r1), (t2, r2) = placa._en_camino
    assert (r1, r2) == (b"OCUPADA:1\r\n", b"DIST_CM:25\r\n")
    assert t2 - t1 == pytest.approx(0.12)
    assert placa.read(100) == b""  # aún no ha dado tiempo a ninguna vuelta


def test_la_distancia_fijada_se_comprueba():
    placa = PlacaVirtual()
    with pytest.raises(ValueError):
        placa.fijar_distancia(-1)
    placa.fijar_distancia(None)  # vuelve a los coches automáticos
    assert placa.distancia_fija is None


def test_el_patron_automatico_trae_y_lleva_coches():
    patron = PatronAutomatico(random.Random(3))
    t0 = time.monotonic()
    medidas = [patron.distancia(t0 + s) for s in range(0, 900, 2)]
    coche = [d for d in medidas if 0 < d < 40]
    nada = [d for d in medidas if d == 0 or d > 150]
    assert coche and nada and len(coche) + len(nada) == len(medidas)
