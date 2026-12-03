"""El simulador de plazas (todo son datos sintéticos)."""
from __future__ import annotations

import random
from datetime import datetime, timedelta

from app.simulador import DEMANDA_HORA_PUNTA, demanda, factor_solar, generar_historial


def test_demanda_siempre_entre_0_y_1():
    inicio = datetime(2026, 12, 14)
    for minutos in range(0, 7 * 24 * 60, 17):
        assert 0.5 < demanda(inicio + timedelta(minutes=minutos)) < 1
    assert demanda(inicio, hora_punta=True) == DEMANDA_HORA_PUNTA


def test_sol_solo_de_dia():
    assert factor_solar(datetime(2026, 12, 14, 3, 0)) == 0
    assert factor_solar(datetime(2026, 12, 14, 13, 0)) > 0.9
    assert factor_solar(datetime(2026, 12, 14, 20, 0)) == 0


def test_historial_alterna_y_es_repetible():
    desde = datetime(2026, 12, 1)
    hasta = desde + timedelta(days=3)
    eventos, finales = generar_historial(["A", "B"], desde, hasta, random.Random(1))
    assert (eventos, finales) == generar_historial(["A", "B"], desde, hasta, random.Random(1))
    for sensor_id in ("A", "B"):
        propios = [e for e in eventos if e["sensor_id"] == sensor_id]
        assert propios[0]["ts"] == desde                        # estado inicial
        assert all(desde <= e["ts"] < hasta for e in propios)
        assert all(a["ocupada"] != b["ocupada"] for a, b in zip(propios, propios[1:]))  # alterna
        assert all(e["origen"] == "historico" for e in propios)
        assert finales[sensor_id] == (propios[-1]["ocupada"], propios[-1]["ts"])


def test_historial_sigue_la_demanda():
    """A la larga, el % del tiempo ocupado se parece a la demanda media del modelo."""
    desde = datetime(2026, 11, 2)
    hasta = desde + timedelta(days=14)
    ids = [f"S{i}" for i in range(40)]
    eventos, _ = generar_historial(ids, desde, hasta, random.Random(3))
    ocupado = 0.0
    for sensor_id in ids:
        propios = [e for e in eventos if e["sensor_id"] == sensor_id] + [{"ts": hasta, "ocupada": None}]
        ocupado += sum((b["ts"] - a["ts"]).total_seconds() for a, b in zip(propios, propios[1:]) if a["ocupada"])
    fraccion = ocupado / (len(ids) * (hasta - desde).total_seconds())
    pasos = range(0, 14 * 24 * 60, 10)
    media = sum(demanda(desde + timedelta(minutes=m)) for m in pasos) / len(pasos)
    assert abs(fraccion - media) < 0.06, (fraccion, media)


def test_controles_del_simulador(cliente):
    sim = cliente.app.state.sim
    info = cliente.portal.call(lambda: sim.configurar(activo=False, velocidad=30, hora_punta=True))
    assert (info["activo"], info["velocidad"], info["hora_punta"]) == (False, 30, True)
    assert info["demanda"] == DEMANDA_HORA_PUNTA
    assert cliente.portal.call(lambda: sim.configurar(velocidad=10_000))["velocidad"] == 600  # con tope

    # La plaza física no se puede forzar: la decide el Arduino
    assert cliente.portal.call(sim.forzar, "HUE-000", True) is False
    # Muy en el futuro, a todas las simuladas les toca cambiar
    assert cliente.portal.call(sim.paso, 10**12) == 47
    resumen = cliente.get("/api/resumen").json()
    assert resumen["libres"] + resumen["ocupadas"] == 47  # la física sigue sin dato
