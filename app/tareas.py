"""Tareas de fondo que se repiten mientras la web está en marcha."""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from .alertas import VigilanteAlertas
from .estado import EstadoPlazas
from .reloj import ahora
from .simulador import Simulador

log = logging.getLogger("hueco.tareas")

# Si entre dos revisiones pasa más de esto, el servidor ha estado parado (el portátil se ha dormido)
PAUSA = timedelta(minutes=1)


async def mantenimiento(estado: EstadoPlazas, sim: Simulador, cada_s: float = 30.0) -> None:
    """Cada 30 s: latidos y batería de los sensores simulados, y se guarda todo en la BD."""
    while True:
        await asyncio.sleep(cada_s)
        try:
            sim.latidos()
            estado.guardar_latidos()
        except Exception:
            log.exception("Fallo en el mantenimiento periódico")


async def vigilar_alertas(vigilante: VigilanteAlertas, cada_s: float = 10.0) -> None:
    """Cada 10 s: ¿algún sensor lleva más de X minutos sin dar señal? ¿Ha vuelto alguno?"""
    anterior = ahora()
    while True:
        await asyncio.sleep(cada_s)
        try:
            momento = ahora()
            if momento - anterior > PAUSA:
                # Con el servidor parado nadie ha podido dar señal: no es culpa de los sensores
                log.info("El servidor ha estado parado %d s (¿portátil dormido?): las alertas cuentan desde ahora",
                         (momento - anterior).total_seconds())
                vigilante.tras_pausa(momento)
            anterior = momento
            vigilante.revisar(momento)
        except Exception:
            log.exception("Fallo al revisar las alertas")
