"""La API pública y el WebSocket."""
from __future__ import annotations

import time

import pytest


def test_plazas_incluye_la_fisica_sin_inventar_su_estado(cliente):
    plazas = cliente.get("/api/plazas").json()
    assert len(plazas) == 48
    fisicas = [p for p in plazas if p["tipo"] == "fisico"]
    assert [p["id"] for p in fisicas] == ["HUE-000"]
    # Sin Arduino, la física o no tiene dato o lo trae la placa VIRTUAL, y lo dice: nunca «arduino»
    assert fisicas[0]["origen"] in (None, "virtual")
    assert fisicas[0]["ocupada"] is None or fisicas[0]["origen"] == "virtual"
    assert all(p["ocupada"] in (True, False) for p in plazas if p["tipo"] == "simulado")


def test_sin_arduino_la_plaza_fisica_la_mueve_la_placa_virtual(cliente):
    for _ in range(50):
        fisica = next(p for p in cliente.get("/api/plazas").json() if p["tipo"] == "fisico")
        if fisica["ocupada"] is not None:
            break
        time.sleep(0.1)
    assert fisica["origen"] == "virtual"
    assert fisica["distancia_cm"] is not None  # la distancia viaja solo como dato
    placa = cliente.get("/api/placa").json()
    assert placa["conexion"] == "virtual" and placa["virtual"] and not placa["en_directo"]
    assert placa["ultima_lectura"]["virtual"]
    assert placa["montaje"]["umbral_cm"] == 40 and placa["montaje"]["pines"]["trig"] == 8


def test_resumen_cuadra(cliente):
    r = cliente.get("/api/resumen").json()
    assert r["total"] == 48
    assert r["libres"] + r["ocupadas"] + r["sin_dato"] == r["total"]
    assert sum(c["total"] for c in r["por_calle"]) == r["total"]
    assert sum(c["libres"] for c in r["por_calle"]) == r["libres"]


def test_barrio_y_estado(cliente):
    barrio = cliente.get("/api/barrio").json()
    assert barrio["punto_partida"]["nombre"] == "Mercat de Russafa"
    estado = cliente.get("/api/estado").json()
    assert estado["simulador"]["plazas"] == 47
    assert cliente.get("/api/salud").json() == {"ok": True}


def test_websocket_manda_la_foto_y_luego_los_cambios(cliente):
    sim = cliente.app.state.sim
    with cliente.websocket_connect("/ws") as ws:
        foto = ws.receive_json()
        assert foto["tipo"] == "snapshot"
        assert len(foto["datos"]["plazas"]) == 48
        assert foto["datos"]["placa"]["sensor_id"] == "HUE-000" and not foto["datos"]["placa"]["en_directo"]
        plaza = next(p for p in foto["datos"]["plazas"] if p["tipo"] == "simulado")

        # Se fuerza un cambio desde el bucle del servidor (como haría el admin)
        assert cliente.portal.call(sim.forzar, plaza["id"], not plaza["ocupada"])
        for _ in range(200):  # el simulador sigue en marcha: puede colarse algún otro cambio
            msg = ws.receive_json()
            if msg["tipo"] == "plaza" and msg["datos"]["id"] == plaza["id"]:
                assert msg["datos"]["ocupada"] is (not plaza["ocupada"])
                assert msg["datos"]["origen"] == "manual"
                break
        else:
            pytest.fail("No llegó el cambio de la plaza por el WebSocket")


def test_pagina_de_inicio(cliente):
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert "HUECO" in respuesta.text
