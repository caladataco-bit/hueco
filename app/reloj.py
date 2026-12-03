"""Hora de la ciudad.

Todas las fechas llevan zona horaria. La BD las guarda en UTC (lo hace SQLModel); para enseñarlas
o agruparlas por horas del día se pasan a la hora local de Valencia con `local()`.
"""
from __future__ import annotations

from datetime import datetime

from .config import obtener_ajustes


def ahora() -> datetime:
    """Hora actual en Valencia (con zona)."""
    return datetime.now(obtener_ajustes().zona)


def local(momento: datetime) -> datetime:
    """La misma fecha expresada en hora de Valencia (para agrupar por hora o por día)."""
    zona = obtener_ajustes().zona
    return momento.replace(tzinfo=zona) if momento.tzinfo is None else momento.astimezone(zona)


def iso(momento: datetime | None) -> str | None:
    """Fecha en ISO 8601 con su zona (p. ej. 2026-12-14T10:30:00+01:00) o None."""
    return None if momento is None else local(momento).isoformat(timespec="seconds")
