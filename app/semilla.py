"""Datos iniciales: las plazas del barrio y el historial simulado."""
from __future__ import annotations

import json
import logging
import random
from datetime import timedelta
from typing import Any

from sqlalchemy import delete, func, insert
from sqlmodel import select

from .config import Ajustes
from .db import sesion
from .estadisticas import CLAVE_FIN_HISTORIAL
from .models import Ajuste, Evento, Sensor
from .reloj import ahora
from .simulador import generar_historial

log = logging.getLogger("hueco.semilla")

HISTORIAL_CADUCA_H = 6  # si el historial acaba hace más de esto, se vuelve a generar hasta ahora


def cargar_barrio(ajustes: Ajustes) -> dict[str, Any]:
    """Plazas, centro del mapa y punto de partida (data/russafa.json)."""
    return json.loads(ajustes.ruta(ajustes.barrio_ruta).read_text(encoding="utf-8"))


def preparar_datos(ajustes: Ajustes) -> None:
    """La primera vez crea las plazas. Siempre se asegura de que hay historial reciente."""
    with sesion() as s:
        hay_sensores = s.exec(select(func.count()).select_from(Sensor)).one() > 0
    if not hay_sensores:
        crear_sensores(ajustes)
    asegurar_historial(ajustes)


def crear_sensores(ajustes: Ajustes) -> None:
    barrio = cargar_barrio(ajustes)
    rng = random.Random(ajustes.sim_semilla)
    with sesion() as s:
        for p in barrio["plazas"]:
            fisica = p["tipo"] == "fisico"
            s.add(Sensor(id=ajustes.sensor_fisico_id if fisica else p["id"], calle=p["calle"],
                         lat=p["lat"], lng=p["lng"], tipo=p["tipo"],
                         bateria_pct=None if fisica else round(rng.uniform(45, 100), 1)))
        s.commit()
    log.info("Creadas %d plazas en %s", len(barrio["plazas"]), barrio["barrio"])


def asegurar_historial(ajustes: Ajustes, forzar: bool = False) -> int:
    """Genera el historial sintético de los últimos días si no hay o se ha quedado viejo.

    También borra lo simulado en directo en sesiones anteriores, para que no se solape con el
    historial nuevo. Los datos reales del Arduino (origen «arduino») no se tocan nunca.
    """
    hasta = ahora()
    with sesion() as s:
        ultimo = s.exec(select(func.max(Evento.ts)).where(Evento.origen == "historico")).one()
        if not forzar and ultimo is not None and hasta - ultimo < timedelta(hours=HISTORIAL_CADUCA_H):
            return 0
        simuladas = s.exec(select(Sensor).where(Sensor.tipo == "simulado", Sensor.estado != "baja")).all()
        s.execute(delete(Evento).where(Evento.origen.in_(("historico", "simulador", "manual", "virtual"))))
        desde = hasta - timedelta(days=ajustes.sim_dias_historial)
        eventos, finales = generar_historial([x.id for x in simuladas], desde, hasta,
                                             random.Random(ajustes.sim_semilla))
        if eventos:
            s.execute(insert(Evento), eventos)
        for sensor in simuladas:
            sensor.ocupada, sensor.ultimo_cambio = finales[sensor.id]
            sensor.ultimo_ping = hasta
            s.add(sensor)
        # Hasta dónde llega el historial: las estadísticas del admin no cuentan más allá
        s.merge(Ajuste(clave=CLAVE_FIN_HISTORIAL, valor=hasta.isoformat()))
        s.commit()
    log.info("Historial simulado: %d eventos de %d plazas (%d días)",
             len(eventos), len(simuladas), ajustes.sim_dias_historial)
    return len(eventos)
