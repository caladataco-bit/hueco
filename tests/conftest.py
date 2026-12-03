"""Preparación común de los tests: cada test usa su propia base de datos temporal."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def entorno(tmp_path, monkeypatch):
    """Ajustes de prueba: BD temporal, simulación repetible y poco historial (para ir rápido)."""
    monkeypatch.setenv("DB_RUTA", str(tmp_path / "hueco_test.db"))
    monkeypatch.setenv("SIM_SEMILLA", "7")
    monkeypatch.setenv("SIM_DIAS_HISTORIAL", "2")
    monkeypatch.setenv("SECRET_KEY", "clave-solo-para-tests")
    monkeypatch.setenv("PLACA_MODO", "virtual")  # los tests nunca tocan los puertos serie de verdad
    from app import db
    from app.config import obtener_ajustes

    obtener_ajustes.cache_clear()
    db.cerrar()
    yield
    db.cerrar()
    obtener_ajustes.cache_clear()


@pytest.fixture()
def cliente(entorno):
    """La web completa (con sus tareas de fondo) lista para recibir peticiones."""
    from app.main import app

    with TestClient(app) as c:
        yield c
