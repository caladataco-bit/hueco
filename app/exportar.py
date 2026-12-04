"""Exportar a CSV el historial de eventos y los leads.

Pensado para abrirlo con Excel en español: separador «;» y UTF-8 con BOM (para que salgan bien
las tildes). Los textos que escribe la gente (nombres, notas…) se protegen para que Excel no los
ejecute como fórmulas si empiezan por =, +, - o @.
"""
from __future__ import annotations

import csv
import io
from collections.abc import Iterable, Iterator
from datetime import datetime, timedelta
from typing import Any

from sqlmodel import col, select

from .db import sesion
from .models import Evento, Lead, Sensor
from .reloj import ahora, local

ORIGENES_REALES = ("arduino",)
ORIGENES_SIMULADOS = ("historico", "simulador", "manual", "virtual")
FILTROS_ORIGEN = {"todos": None, "arduino": ORIGENES_REALES, "simulados": ORIGENES_SIMULADOS}
LOTE = 2000  # filas por trozo al enviar el archivo


def texto_seguro(valor: Any) -> str:
    """Un texto escrito por alguien, listo para una celda (sin fórmulas de Excel escondidas)."""
    texto = "" if valor is None else str(valor)
    return "'" + texto if texto[:1] in ("=", "+", "-", "@", "\t", "\r") else texto


def _fecha(momento: datetime | None) -> str:
    return "" if momento is None else local(momento).strftime("%Y-%m-%d %H:%M:%S")


def _csv(cabecera: list[str], filas: Iterable[list[Any]]) -> Iterator[str]:
    """Genera el CSV a trozos (no hace falta tenerlo entero en memoria)."""
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    salida.write("﻿")  # BOM: Excel reconoce el UTF-8
    escritor.writerow(cabecera)
    for n, fila in enumerate(filas, 1):
        escritor.writerow(fila)
        if n % LOTE == 0:
            yield salida.getvalue()
            salida.seek(0)
            salida.truncate()
    yield salida.getvalue()


def eventos_csv(dias: int = 7, origen: str = "todos") -> Iterator[str]:
    """Historial de cambios libre ↔ ocupada. `dias=0` = todo. La columna dato_real dice si es del Arduino."""
    consulta = (select(Evento.ts, Evento.sensor_id, Sensor.calle, Evento.ocupada, Evento.origen, Evento.distancia_cm)
                .join(Sensor, col(Sensor.id) == Evento.sensor_id).order_by(Evento.ts, Evento.sensor_id))
    if dias > 0:
        consulta = consulta.where(Evento.ts >= ahora() - timedelta(days=dias))
    if FILTROS_ORIGEN.get(origen):
        consulta = consulta.where(col(Evento.origen).in_(FILTROS_ORIGEN[origen]))
    with sesion() as s:
        filas = s.exec(consulta).all()
    return _csv(
        ["fecha_hora", "sensor", "calle", "estado", "origen", "dato_real", "distancia_cm"],
        ([_fecha(ts), sensor_id, texto_seguro(calle), "ocupada" if ocupada else "libre", origen_,
          "sí" if origen_ in ORIGENES_REALES else "no (simulado)", "" if distancia is None else distancia]
         for ts, sensor_id, calle, ocupada, origen_, distancia in filas),
    )


def leads_csv() -> Iterator[str]:
    with sesion() as s:
        leads = s.exec(select(Lead).order_by(col(Lead.creado_en))).all()
    return _csv(
        ["id", "fecha", "ayuntamiento", "nombre", "cargo", "email", "telefono", "plazas_estimadas",
         "idioma", "estado", "notas", "mensaje", "actualizado"],
        ([x.id, _fecha(x.creado_en), texto_seguro(x.ayuntamiento), texto_seguro(x.nombre), texto_seguro(x.cargo),
          texto_seguro(x.email), texto_seguro(x.telefono), "" if x.plazas_estimadas is None else x.plazas_estimadas,
          x.idioma, x.estado, texto_seguro(x.notas), texto_seguro(x.mensaje), _fecha(x.actualizado_en)]
         for x in leads),
    )


def nombre_archivo(base: str) -> str:
    return f"hueco_{base}_{ahora():%Y-%m-%d_%H%M}.csv"
