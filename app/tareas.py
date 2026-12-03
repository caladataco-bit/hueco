"""Tareas de fondo que se repiten mientras la web está en marcha."""
from __future__ import annotations

import asyncio
import logging

from .estado import EstadoPlazas
from .simulador import Simulador

log = logging.getLogger("hueco.tareas")


async def mantenimiento(estado: EstadoPlazas, sim: Simulador, cada_s: float = 30.0) -> None:
    """Cada 30 s: latidos y batería de los sensores simulados, y se guarda todo en la BD."""
    while True:
        await asyncio.sleep(cada_s)
        try:
            sim.latidos()
            estado.guardar_latidos()
        except Exception:
            log.exception("Fallo en el mantenimiento periódico")
