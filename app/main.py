"""Web de HUECO: punto de entrada (FastAPI).

Se arranca con `python3 run.py` (o, a mano, `uvicorn app.main:app`).
"""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import tareas
from .arduino.servicio import ServicioPlaca
from .config import RAIZ, obtener_ajustes
from .db import cerrar, crear_tablas
from .estado import EstadoPlazas
from .rutas import api, publico, ws
from .semilla import cargar_barrio, preparar_datos
from .simulador import Simulador
from .tiempo_real import Hub

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(name)s · %(message)s",
                    datefmt="%H:%M:%S")
log = logging.getLogger("hueco")


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    """Al arrancar: BD, datos iniciales, estado en memoria y tareas de fondo. Al parar: guardar."""
    ajustes = obtener_ajustes()
    crear_tablas()
    preparar_datos(ajustes)

    hub = Hub()
    estado = EstadoPlazas(hub)
    estado.cargar()
    sim = Simulador(estado, velocidad=ajustes.sim_velocidad, activo=ajustes.sim_activo,
                    semilla=ajustes.sim_semilla)
    sim.preparar()
    placa = ServicioPlaca(ajustes, estado, hub)  # la plaza física: Arduino o placa virtual

    app.state.ajustes = ajustes
    app.state.barrio = cargar_barrio(ajustes)
    app.state.hub, app.state.estado, app.state.sim, app.state.placa = hub, estado, sim, placa

    placa.arrancar()
    fondo = [asyncio.create_task(sim.bucle(), name="simulador"),
             asyncio.create_task(tareas.mantenimiento(estado, sim), name="mantenimiento")]
    log.info("HUECO listo: %d plazas (%d simuladas) en %s",
             len(estado.plazas), len(sim.plazas()), app.state.barrio["barrio"])
    try:
        yield
    finally:
        await placa.parar()  # suelta el puerto serie
        for tarea in fondo:
            tarea.cancel()
        await asyncio.gather(*fondo, return_exceptions=True)
        estado.guardar_latidos()
        cerrar()


app = FastAPI(title="HUECO", summary="Plazas de aparcamiento libres en tiempo real",
              lifespan=ciclo_de_vida, docs_url="/api/docs", redoc_url=None)
app.mount("/static", StaticFiles(directory=RAIZ / "app" / "static"), name="static")
app.mount("/marca", StaticFiles(directory=RAIZ / "assets" / "brand"), name="marca")  # logo, icono y favicon
app.include_router(api.router)
app.include_router(ws.router)
app.include_router(publico.router)
