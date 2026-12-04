"""Estadísticas del panel: mapa de calor, rotación y tiempo medio de ocupación.

Se calculan con los eventos (cambios libre ↔ ocupada) del historial de las plazas simuladas.
OJO: ese historial es SINTÉTICO (lo genera el simulador a velocidad real al arrancar), así que
estas cifras son de demostración y el panel lo dice. No se usa lo simulado en directo, que va
acelerado (×15) y las inflaría. La plaza física (Arduino) se cuenta aparte, con sus datos reales.
"""
from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import and_, func
from sqlmodel import col, select

from .db import sesion
from .models import Ajuste, Evento
from .reloj import iso

CLAVE_FIN_HISTORIAL = "historial_hasta"
DIAS_SEMANA = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")


def _hora_utc(momento: datetime) -> datetime:
    """Inicio de la hora (en UTC) en la que cae un momento. En España las horas locales empiezan a la
    vez que las UTC (el desfase es de horas enteras), así que sirve para agrupar por hora local."""
    return momento.astimezone(UTC).replace(minute=0, second=0, microsecond=0)


def repartir(inicio: datetime, fin: datetime, ocupada: bool,
             ocupado: dict[datetime, float], observado: dict[datetime, float]) -> None:
    """Suma un tramo [inicio, fin) a los segundos observados (y ocupados) de cada hora que toca."""
    t = inicio.astimezone(UTC)
    fin = fin.astimezone(UTC)
    while t < fin:
        hora = _hora_utc(t)
        corte = min(hora + timedelta(hours=1), fin)
        segundos = (corte - t).total_seconds()
        observado[hora] += segundos
        if ocupada:
            ocupado[hora] += segundos
        t = corte


def resumir(eventos: dict[str, list[tuple[datetime, bool]]], iniciales: dict[str, bool],
            desde: datetime, hasta: datetime, zona: ZoneInfo, max_dias: int = 7) -> dict[str, Any]:
    """Cálculo puro (sin BD): eventos de cada plaza en la ventana [desde, hasta] y su estado justo antes.

    - Mapa de calor: % del tiempo ocupado en cada hora de cada día (hora local).
    - Rotación: llegadas (libre → ocupada) por plaza y día.
    - Tiempo medio: duración de las ocupaciones que empiezan y acaban dentro de la ventana.
    """
    ocupado: dict[datetime, float] = defaultdict(float)
    observado: dict[datetime, float] = defaultdict(float)
    llegadas = 0
    duraciones: list[float] = []
    plazas = set(eventos) | set(iniciales)
    for sensor_id in plazas:
        estado = iniciales.get(sensor_id)  # None = aún no se sabe (hasta su primer evento)
        t, inicio_ocupacion = desde, None
        for ts, ocupada in eventos.get(sensor_id, []):
            if estado is not None:
                repartir(t, ts, estado, ocupado, observado)
            if estado is False and ocupada:
                llegadas += 1
                inicio_ocupacion = ts
            elif estado is True and not ocupada and inicio_ocupacion is not None:
                duraciones.append((ts - inicio_ocupacion).total_seconds() / 60)
                inicio_ocupacion = None
            estado, t = ocupada, ts
        if estado is not None:
            repartir(t, hasta, estado, ocupado, observado)

    def porcentaje(hora: datetime) -> float | None:
        visto = observado.get(hora, 0.0)
        return round(ocupado.get(hora, 0.0) / visto, 3) if visto > 0 else None

    # Una fila por día local que toca la ventana (como mucho los últimos `max_dias`), del más
    # antiguo a hoy, y una columna por hora
    ultimo_dia = hasta.astimezone(zona).date()
    dias = min(max_dias, (ultimo_dia - desde.astimezone(zona).date()).days + 1)
    filas = []
    for i in range(dias - 1, -1, -1):
        dia = ultimo_dia - timedelta(days=i)
        valores = [porcentaje(_hora_utc(datetime(dia.year, dia.month, dia.day, h, tzinfo=zona)))
                   for h in range(24)]
        filas.append({"dia": dia.isoformat(), "etiqueta": f"{DIAS_SEMANA[dia.weekday()]} {dia.day}",
                      "valores": valores})

    # Perfil del día: la media de cada hora en toda la ventana
    por_hora_ocupado: dict[int, float] = defaultdict(float)
    por_hora_visto: dict[int, float] = defaultdict(float)
    for hora, visto in observado.items():
        h = hora.astimezone(zona).hour
        por_hora_visto[h] += visto
        por_hora_ocupado[h] += ocupado.get(hora, 0.0)
    perfil = [round(por_hora_ocupado[h] / por_hora_visto[h], 3) if por_hora_visto[h] else None for h in range(24)]

    total_ocupado, total_visto = sum(ocupado.values()), sum(observado.values())
    dias_reales = max((hasta - desde).total_seconds() / 86400, 1 / 24)
    return {
        "desde": iso(desde), "hasta": iso(hasta), "plazas": len(plazas),
        "calor": filas, "perfil": perfil,
        "ocupacion_media": round(total_ocupado / total_visto, 3) if total_visto else None,
        "llegadas": llegadas,
        "rotacion": round(llegadas / len(plazas) / dias_reales, 2) if plazas else None,
        "ocupaciones": len(duraciones),
        "duracion_media_min": round(statistics.fmean(duraciones), 1) if duraciones else None,
        "duracion_mediana_min": round(statistics.median(duraciones), 1) if duraciones else None,
    }


def fin_historial() -> datetime | None:
    """Hasta cuándo llega el historial sintético (lo apunta semilla.asegurar_historial)."""
    with sesion() as s:
        guardado = s.get(Ajuste, CLAVE_FIN_HISTORIAL)
        if guardado is not None:
            try:
                return datetime.fromisoformat(guardado.valor)
            except ValueError:
                pass
        return s.exec(select(func.max(Evento.ts)).where(Evento.origen == "historico")).one()


def calcular_historial(zona: ZoneInfo, dias: int = 7) -> dict[str, Any] | None:
    """Estadísticas de los últimos `dias` días del historial simulado (None si no hay historial)."""
    hasta = fin_historial()
    if hasta is None:
        return None
    with sesion() as s:
        # La ventana: los últimos `dias` días, o menos si el historial es más corto
        inicio = s.exec(select(func.min(Evento.ts)).where(Evento.origen == "historico")).one()
        desde = max(hasta - timedelta(days=dias), inicio or hasta)
        filas = s.exec(select(Evento.sensor_id, Evento.ts, Evento.ocupada)
                       .where(Evento.origen == "historico", Evento.ts >= desde, Evento.ts <= hasta)
                       .order_by(Evento.sensor_id, Evento.ts)).all()
        # El estado de cada plaza justo antes de la ventana: su último evento anterior
        anterior = (select(Evento.sensor_id, func.max(Evento.ts).label("ts"))
                    .where(Evento.origen == "historico", Evento.ts < desde)
                    .group_by(Evento.sensor_id).subquery())
        previos = s.exec(select(Evento.sensor_id, Evento.ocupada).join(
            anterior, and_(col(Evento.sensor_id) == anterior.c.sensor_id, col(Evento.ts) == anterior.c.ts))
            .where(Evento.origen == "historico")).all()
    eventos: dict[str, list[tuple[datetime, bool]]] = defaultdict(list)
    for sensor_id, ts, ocupada in filas:
        eventos[sensor_id].append((ts, ocupada))
    return resumir(eventos, dict(previos), desde, hasta, zona, max_dias=dias)


def datos_reales(sensor_id: str, desde: datetime) -> dict[str, Any]:
    """Lo que ha registrado de verdad el Arduino (origen «arduino»): cambios totales y recientes."""
    with sesion() as s:
        total = s.exec(select(func.count()).select_from(Evento)
                       .where(Evento.sensor_id == sensor_id, Evento.origen == "arduino")).one()
        recientes = s.exec(select(func.count()).select_from(Evento)
                           .where(Evento.sensor_id == sensor_id, Evento.origen == "arduino",
                                  Evento.ts >= desde)).one()
        ultimo = s.exec(select(func.max(Evento.ts))
                        .where(Evento.sensor_id == sensor_id, Evento.origen == "arduino")).one()
    return {"cambios": total, "cambios_24h": recientes, "ultimo": iso(ultimo)}
