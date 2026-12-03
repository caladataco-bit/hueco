"""La API pública y el WebSocket."""
from __future__ import annotations

import pytest


def test_plazas_incluye_la_fisica_sin_inventar_su_estado(cliente):
    plazas = cliente.get("/api/plazas").json()
    assert len(plazas) == 48
    fisicas = [p for p in plazas if p["tipo"] == "fisico"]
    assert [p["id"] for p in fisicas] == ["HUE-000"]
    # Sin placa conectada, la física no tiene dato: nunca se rellena con algo inventado
    assert fisicas[0]["ocupada"] is None
    assert all(p["ocupada"] in (True, False) for p in plazas if p["tipo"] == "simulado")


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
