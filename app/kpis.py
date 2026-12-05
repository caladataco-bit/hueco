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


# Los tres supuestos, cada uno con su fuente (la web la enseña junto a la fórmula, igual en los dos
# idiomas: por eso es una cita y no una frase). Los usan el modo pitch (minutos y CO₂) y la fórmula
# del CO₂ de la landing (apartado ODS). Elegidos a la baja: mejor quedarse corto que inflar lo que
# ahorra HUECO. Comprobados en los documentos originales en diciembre de 2026:
#
# - minutos_vuelta = 3,57: tiempo medio buscando aparcamiento en Europa (tabla 2: media de 26
#   observaciones de 6 estudios en Zúrich, Lyon y Turnhout; del 5 % al 95 %: 1,40-8,98 min).
#   Kehlbacher, Rybczak, Rauch y Hellekes (DLR y TU Berlin), «Estimating Parking Search Times for
#   Transport Modelling in Europe», hEART 2025.
#   https://transp-or.epfl.ch/heart/2025/abstracts/hEART_2025_shortpaper_64.pdf
#   (Shoup da 8,1 min de media en 16 estudios de 1927 a 2001, pero él mismo avisa de que esos datos
#   son selectivos: se midió donde se esperaba encontrar coches dando vueltas.)
# - km_vuelta = 0,8: distancia media hasta encontrar sitio en la calle, media milla (0,80 km) en 240
#   búsquedas en Westwood Village, Los Ángeles (3,3 min de media).
#   Shoup, «Cruising for Parking», ACCESS n.º 30, primavera de 2007, p. 18.
#   https://escholarship.org/uc/item/6sn7s1x2
# - g_co2_km = 157: turismo (M1) de gasóleo, año 2025: 0,157 kg de CO₂ por km (0,159 en CO₂e con
#   CH₄ y N₂O; el de gasolina es 0,182). Es el más bajo de los dos. Media del parque según el
#   Sistema Español de Inventario: un coche buscando sitio a poca velocidad emite más.
#   MITECO, «Factores de emisión 2007-2025», versión 6 (7 de mayo de 2026), hoja «3. Vehículos y
#   maquinaria», opción A.2 (distancia recorrida), factores por gases.
#   https://www.miteco.gob.es/content/dam/miteco/es/cambio-climatico/temas/mitigacion-politicas-y-medidas/factoresemision_tcm30-542746.xlsx
#
# Para cambiar uno: el valor y su fuente, y aquí al lado de dónde sale. Supuesto(None) = pendiente.
SUPUESTOS: dict[str, Supuesto] = {
    # minutos que pasa buscando sitio quien no sabe dónde hay
    "minutos_vuelta": Supuesto(3.57, "Kehlbacher et al. (2025), Estimating Parking Search Times for "
                                     "Transport Modelling in Europe, hEART 2025"),
    # km que recorre mientras busca
    "km_vuelta": Supuesto(0.8, "Shoup (2007), Cruising for Parking, ACCESS 30 (½ mi)"),
    # g de CO₂ que emite por km un coche
    "g_co2_km": Supuesto(157, "MITECO (2026), Factores de emisión 2007-2025 v6: turismo diésel, 2025 (CO₂)"),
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
