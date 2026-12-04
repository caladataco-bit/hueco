"""Piezas comunes del tiempo real y del admin: las «fotos» completas del estado y el reset de la demo."""
from __future__ import annotations

import logging
import time
from typing import Any

from . import leads
from .semilla import asegurar_historial
from .tiempo_real import ADMIN, PUBLICO

log = logging.getLogger("hueco.panel")


def foto_publica(st: Any) -> dict[str, Any]:
    """Lo que recibe cualquier navegador al conectarse: todas las plazas, el resumen y la placa."""
    return {"plazas": st.estado.lista(), "resumen": st.estado.resumen(), "placa": st.placa.publico()}


def foto_admin(st: Any) -> dict[str, Any]:
    """Lo que el admin recibe además: conexión con la placa, log serie, simulador, alertas y leads."""
    return {"conexion": st.placa.info(), "notas": st.placa.notas(), "simulador": st.sim.info(),
            "alertas": st.alertas.info(), "leads": leads.contar()}


def reset_demo(st: Any) -> dict[str, Any]:
    """«Reset demo»: deja la demo como recién arrancada sin tocar lo que es real.

    Rehace el historial simulado, reparte de nuevo las plazas simuladas según la hora, quita la hora
    punta y los fallos simulados, vuelve a la velocidad del .env y cierra las alertas. No toca los
    leads, ni los sensores dados de alta, ni los datos del Arduino (origen «arduino»).
    """
    inicio = time.monotonic()
    sim, estado, ajustes = st.sim, st.estado, st.ajustes
    sim.activo = False  # quieto mientras se rehace el historial
    eventos = asegurar_historial(ajustes, forzar=True)
    estado.cargar()
    sim.reiniciar(velocidad=ajustes.sim_velocidad, activo=ajustes.sim_activo)
    sim.latidos()  # todos los sensores simulados dan señal ya: ninguna alerta vieja
    st.alertas.resolver_todas()
    st.hub.emitir(PUBLICO, "snapshot", foto_publica(st))
    st.hub.emitir(ADMIN, "admin", foto_admin(st))
    segundos = round(time.monotonic() - inicio, 2)
    log.info("Reset de la demo: %d eventos simulados nuevos en %.2f s", eventos, segundos)
    return {"eventos": eventos, "segundos": segundos}
