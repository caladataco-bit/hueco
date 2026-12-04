"""Leads: ayuntamientos que piden un piloto (desde la landing o añadidos a mano en el admin).

Son datos reales de personas: nunca se inventan ni se rellenan con ejemplos.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import func
from sqlmodel import col, select

from .db import sesion
from .models import ESTADOS_LEAD, Lead
from .reloj import ahora, iso


def a_dict(lead: Lead) -> dict[str, Any]:
    return {
        "id": lead.id, "ayuntamiento": lead.ayuntamiento, "nombre": lead.nombre, "cargo": lead.cargo,
        "email": lead.email, "telefono": lead.telefono, "plazas_estimadas": lead.plazas_estimadas,
        "mensaje": lead.mensaje, "idioma": lead.idioma, "estado": lead.estado, "notas": lead.notas,
        "creado_en": iso(lead.creado_en), "actualizado_en": iso(lead.actualizado_en),
    }


def listar() -> list[dict[str, Any]]:
    """Todos los leads, los más recientes primero."""
    with sesion() as s:
        return [a_dict(x) for x in s.exec(select(Lead).order_by(col(Lead.creado_en).desc())).all()]


def contar() -> dict[str, int]:
    """Cuántos hay en cada estado (para los contadores del panel)."""
    with sesion() as s:
        filas = s.exec(select(Lead.estado, func.count()).group_by(Lead.estado)).all()
    cuentas = {estado: 0 for estado in ESTADOS_LEAD}
    cuentas.update({estado: n for estado, n in filas})
    return {**cuentas, "total": sum(cuentas.values())}


def crear(**datos: Any) -> Lead:
    lead = Lead(**datos)
    with sesion() as s:
        s.add(lead)
        s.commit()
        s.refresh(lead)
    return lead


def actualizar(lead_id: int, **cambios: Any) -> Lead | None:
    """Cambia el estado o las notas de un lead."""
    with sesion() as s:
        lead = s.get(Lead, lead_id)
        if lead is None:
            return None
        for campo, valor in cambios.items():
            if valor is not None:
                setattr(lead, campo, valor)
        lead.actualizado_en = ahora()
        s.add(lead)
        s.commit()
        s.refresh(lead)
    return lead


def borrar(lead_id: int) -> bool:
    with sesion() as s:
        lead = s.get(Lead, lead_id)
        if lead is None:
            return False
        s.delete(lead)
        s.commit()
    return True
