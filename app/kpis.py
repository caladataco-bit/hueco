"""KPIs estimados: minutos y CO₂ ahorrados (modo pitch) y los supuestos de la fórmula del CO₂ (landing).

Son ESTIMACIONES, nunca medidas. Salen de contar los aparcamientos de la demo y de tres supuestos
que pone el equipo, cada uno con su fuente. Mientras un supuesto esté vacío (None), la web enseña
«[PENDIENTE: …]» en su lugar y no calcula ese KPI: nunca un número inventado.

Las fórmulas son las mismas que enseña la web:
    vueltas evitadas  = aparcamientos de la demo
                        (supuesto: cada coche que aparca llega directo con HUECO y se ahorra la vuelta)
    minutos ahorrados = vueltas evitadas × minutos por vuelta
    CO₂ evitado (kg)  = vueltas evitadas × km por vuelta × g de CO₂ por km ÷ 1000
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlmodel import func, select

from .db import sesion
from .models import Evento


@dataclass(frozen=True)
class Supuesto:
    valor: float | None   # None = pendiente: la web enseña [PENDIENTE: …]
    fuente: str = ""      # de dónde sale el número (estudio, web, cálculo propio…); se enseña en la fórmula


# Rellenad aquí los tres supuestos, cada uno con su fuente. Por ejemplo:
#     "km_vuelta": Supuesto(1.5, "Nombre del estudio, año"),
# Los usan el modo pitch (minutos y CO₂) y la fórmula del CO₂ de la landing (apartado ODS).
SUPUESTOS: dict[str, Supuesto] = {
    "minutos_vuelta": Supuesto(None),   # minutos que pasa buscando sitio quien no sabe dónde hay
    "km_vuelta": Supuesto(None),        # km que recorre mientras busca
    "g_co2_km": Supuesto(None),         # g de CO₂ que emite por km un coche medio
}


def supuestos_publicos(supuestos: dict[str, Supuesto] | None = None) -> dict[str, dict[str, Any]]:
    """Los supuestos tal cual, para la página (valor None = pendiente)."""
    return {clave: {"valor": s.valor, "fuente": s.fuente} for clave, s in (supuestos or SUPUESTOS).items()}


def estimar(vueltas: int, supuestos: dict[str, Supuesto] | None = None) -> dict[str, float | None]:
    """Minutos y kg de CO₂ estimados para tantas vueltas evitadas (None si falta algún supuesto)."""
    s = supuestos or SUPUESTOS
    minutos, km, gramos = s["minutos_vuelta"].valor, s["km_vuelta"].valor, s["g_co2_km"].valor
    return {
        "minutos": None if minutos is None else vueltas * minutos,
        "co2_kg": None if km is None or gramos is None else vueltas * km * gramos / 1000,
    }


def contar_aparcamientos(desde: datetime) -> int:
    """Aparcamientos de la demo desde `desde`: plazas que han pasado a ocupadas.

    Cuentan las simuladas, la física (Arduino o virtual) y las ocupadas a mano desde el panel: todo
    es la demo. No cuenta el historial sintético de los 14 días anteriores (origen «historico»).
    """
    with sesion() as s:
        return s.exec(select(func.count()).select_from(Evento)
                      .where(Evento.ocupada == True,  # noqa: E712 (así lo entiende SQLAlchemy)
                             Evento.origen != "historico", Evento.ts >= desde)).one()
