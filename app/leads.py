"""Leads: ayuntamientos que piden un piloto (desde la landing o añadidos a mano en el admin).

Son datos reales de personas: nunca se inventan ni se rellenan con ejemplos.
El formulario público de la landing pasa por `validar_solicitud` y por un `FrenoEnvios` (límite por IP).
"""
from __future__ import annotations

import re
import time
from collections import deque
from collections.abc import Callable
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


# ---------- Formulario público «Solicita un piloto» ----------
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TELEFONO = re.compile(r"^\+?[0-9 ().-]{6,40}$")
LARGO_MAX = {"ayuntamiento": 120, "nombre": 120, "cargo": 120, "email": 200, "telefono": 40, "mensaje": 2000}
OBLIGATORIOS = ("ayuntamiento", "nombre", "email")
SI = {"1", "true", "on", "si", "sí", "yes"}


def validar_solicitud(datos: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Limpia y comprueba lo que llega del formulario.

    Devuelve (valores, errores): `errores` es {campo: código}; la página traduce cada código a un
    mensaje en su idioma (i18n: landing_js.errores).
    """
    def texto(campo: str) -> str:
        valor = datos.get(campo)
        return "" if valor is None else " ".join(str(valor).split()) if campo != "mensaje" else str(valor).strip()

    valores: dict[str, Any] = {}
    errores: dict[str, str] = {}
    for campo, maximo in LARGO_MAX.items():
        valor = texto(campo)
        if campo in OBLIGATORIOS and not valor:
            errores[campo] = "requerido"
        elif campo in ("ayuntamiento", "nombre") and len(valor) < 2:
            errores[campo] = "corto"
        elif len(valor) > maximo:
            errores[campo] = "largo"
        valores[campo] = valor
    if valores["email"] and "email" not in errores and not EMAIL.match(valores["email"]):
        errores["email"] = "email"
    if valores["telefono"] and "telefono" not in errores and not TELEFONO.match(valores["telefono"]):
        errores["telefono"] = "telefono"

    plazas = texto("plazas_estimadas").replace(".", "").replace(",", "")
    valores["plazas_estimadas"] = None
    if plazas:
        if plazas.isdigit() and 1 <= int(plazas) <= 1_000_000:
            valores["plazas_estimadas"] = int(plazas)
        else:
            errores["plazas_estimadas"] = "numero"

    acepto = datos.get("acepto")
    if not (acepto is True or str(acepto).strip().lower() in SI):
        errores["acepto"] = "consentimiento"
    return valores, errores


class FrenoEnvios:
    """Límite de solicitudes: como mucho `por_ip` cada `ventana_s` desde una misma IP y `total` por hora.

    Solo cuentan los envíos aceptados: quien se equivoca en un campo puede corregirlo sin gastar cupo.
    Con un túnel (URL_PUBLICA) todas las visitas pueden llegar con la misma IP; por eso el cupo es amplio:
    contra el spam de verdad está la trampa para robots del formulario.
    """

    def __init__(self, por_ip: int = 10, ventana_s: float = 600, total: int = 100,
                 reloj: Callable[[], float] = time.monotonic) -> None:
        self.por_ip, self.ventana_s, self.total = por_ip, ventana_s, total
        self._reloj = reloj   # se puede cambiar en los tests para no esperar de verdad
        self._ips: dict[str, deque[float]] = {}
        self._todos: deque[float] = deque()

    def _limpiar(self, cola: deque[float], ventana: float, ahora_s: float) -> None:
        while cola and ahora_s - cola[0] > ventana:
            cola.popleft()

    def puede(self, ip: str) -> bool:
        ahora_s = self._reloj()
        self._limpiar(self._todos, 3600, ahora_s)
        cola = self._ips.get(ip, deque())
        self._limpiar(cola, self.ventana_s, ahora_s)
        return len(cola) < self.por_ip and len(self._todos) < self.total

    def anotar(self, ip: str) -> None:
        ahora_s = self._reloj()
        if len(self._ips) > 1000:  # que nadie llene la memoria probando desde mil IPs
            self._ips.clear()
        self._ips.setdefault(ip, deque()).append(ahora_s)
        self._todos.append(ahora_s)
