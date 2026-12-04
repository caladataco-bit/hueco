"""API pública (solo lectura): estado de las plazas y del sistema."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

from ..reloj import ahora, iso

router = APIRouter(prefix="/api", tags=["público"])


@router.get("/plazas")
def plazas(request: Request) -> list[dict[str, Any]]:
    """Todas las plazas activas con su estado actual."""
    return request.app.state.estado.lista()


@router.get("/resumen")
def resumen(request: Request) -> dict[str, Any]:
    """Plazas libres, ocupadas y sin dato, en total y por calle."""
    return request.app.state.estado.resumen()


@router.get("/barrio")
def barrio(request: Request) -> dict[str, Any]:
    """Centro del mapa, zoom y punto de partida por defecto para «la libre más cercana»."""
    b = request.app.state.barrio
    return {"barrio": b["barrio"], "centro": b["centro"], "zoom": b["zoom"],
            "punto_partida": b["punto_partida"], "fuente": b["fuente"]}


@router.get("/calles")
def calles(request: Request) -> FileResponse:
    """Calles del barrio en GeoJSON (OpenStreetMap): el plano propio si no cargan las teselas."""
    ajustes = request.app.state.ajustes
    return FileResponse(ajustes.ruta(ajustes.calles_ruta), media_type="application/geo+json")


@router.get("/estado")
def estado(request: Request) -> dict[str, Any]:
    """Estado del sistema: simulador y navegadores conectados."""
    st = request.app.state
    return {"simulador": st.sim.info(), "conectados": st.hub.conectados, "hora": iso(ahora())}


@router.get("/placa")
def placa(request: Request) -> dict[str, Any]:
    """La plaza física: si la placa está en directo o es la virtual, el puerto y la última lectura."""
    return request.app.state.placa.info()


@router.get("/salud")
def salud() -> dict[str, bool]:
    """Para comprobar que el servidor responde."""
    return {"ok": True}
