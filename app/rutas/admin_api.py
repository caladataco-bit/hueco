"""API del panel de administración (todo exige haber entrado con la contraseña).

Las rutas que tocan el estado en vivo son `async`: así se ejecutan en el bucle de la web, que es el
único que cambia las plazas y habla con los WebSocket (ver app/estado.py).
"""
from __future__ import annotations

import asyncio
import math
import random
import re
from datetime import datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlmodel import select

from .. import kpis, leads
from ..arduino.conexion import PlacaNoDisponible
from ..db import sesion
from ..estadisticas import calcular_historial, datos_reales
from ..exportar import eventos_csv, leads_csv, nombre_archivo
from ..models import Sensor
from ..panel import reset_demo
from ..reloj import ahora, iso
from ..sesion import exigir_admin
from ..tiempo_real import ADMIN

router = APIRouter(prefix="/admin", dependencies=[Depends(exigir_admin)], include_in_schema=False)

RADIO_BARRIO_M = 3000   # un sensor nuevo tiene que caer cerca de Russafa (evita coordenadas mal puestas)
PATRON_ID = re.compile(r"^HUE-(\d+)$")
EstadoLead = Literal["nuevo", "contactado", "reunion", "cerrado"]


def _st(request: Request) -> Any:
    return request.app.state


def _error(codigo: int, mensaje: str) -> HTTPException:
    return HTTPException(codigo, mensaje)


# ---------- Resumen (dashboard) ----------
@router.get("/api/estadisticas")
async def estadisticas(request: Request) -> dict[str, Any]:
    st = _st(request)
    momento = ahora()
    historial, fisico = await asyncio.to_thread(
        lambda: (calcular_historial(st.ajustes.zona),
                 datos_reales(st.ajustes.sensor_fisico_id, momento - timedelta(hours=24))))
    plazas = list(st.estado.plazas.values())
    activas = [p for p in plazas if p.estado == "activo"]
    limite = momento - timedelta(minutes=st.alertas.minutos)
    con_senal = sum(1 for p in activas if p.ultimo_ping is not None and p.ultimo_ping >= limite)
    return {
        "hora": iso(momento),
        "ahora": st.estado.resumen(),
        "sensores": {"activos": len(activas), "con_senal": con_senal, "sin_senal": len(activas) - con_senal,
                     "mantenimiento": sum(1 for p in plazas if p.estado == "mantenimiento"),
                     "minutos": st.alertas.minutos},
        "historial": historial,
        "fisico": {**fisico, "id": st.ajustes.sensor_fisico_id, "placa": st.placa.publico()},
    }


# ---------- Sensores ----------
class SensorNuevo(BaseModel):
    id: str | None = Field(default=None, max_length=20, pattern=r"^[A-Za-z]{2,6}-\d{1,5}$")
    calle: str = Field(min_length=2, max_length=80)
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    estado: Literal["activo", "mantenimiento"] = "activo"


class SensorCambios(BaseModel):
    calle: str | None = Field(default=None, min_length=2, max_length=80)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    estado: Literal["activo", "mantenimiento", "baja"] | None = None


def _sensor_dict(x: Sensor) -> dict[str, Any]:
    return {"id": x.id, "calle": x.calle, "lat": x.lat, "lng": x.lng, "tipo": x.tipo, "estado": x.estado,
            "ultimo_ping": iso(x.ultimo_ping), "creado_en": iso(x.creado_en)}


def _siguiente_id(ids: list[str]) -> str:
    numeros = [int(m[1]) for i in ids if (m := PATRON_ID.match(i))]
    return f"HUE-{max(numeros, default=0) + 1:03d}"


def _comprobar_sitio(st: Any, lat: float, lng: float) -> None:
    centro = st.barrio["centro"]
    rad = math.pi / 180
    d_lat, d_lng = (lat - centro["lat"]) * rad, (lng - centro["lng"]) * rad
    h = math.sin(d_lat / 2) ** 2 + math.cos(lat * rad) * math.cos(centro["lat"] * rad) * math.sin(d_lng / 2) ** 2
    if 2 * 6371000 * math.asin(math.sqrt(h)) > RADIO_BARRIO_M:
        raise _error(422, "Ese punto cae lejos de Russafa: coloca el sensor en una calle del barrio.")


@router.get("/api/sensores")
def sensores() -> dict[str, Any]:
    """Los sensores dados de baja (los activos llegan por WebSocket) y el próximo ID libre."""
    with sesion() as s:
        todos = s.exec(select(Sensor).order_by(Sensor.id)).all()
    return {"bajas": [_sensor_dict(x) for x in todos if x.estado == "baja"],
            "siguiente_id": _siguiente_id([x.id for x in todos])}


@router.post("/api/sensores", status_code=status.HTTP_201_CREATED)
async def alta_sensor(datos: SensorNuevo, request: Request) -> dict[str, Any]:
    """Alta de un sensor (siempre simulado: el físico es el del Arduino, SENSOR_FISICO_ID)."""
    st = _st(request)
    _comprobar_sitio(st, datos.lat, datos.lng)
    with sesion() as s:
        ids = list(s.exec(select(Sensor.id)).all())
    sensor_id = (datos.id or _siguiente_id(ids)).upper()
    if sensor_id in ids:
        raise _error(409, f"Ya hay un sensor {sensor_id}. Elige otro ID.")
    sensor = Sensor(id=sensor_id, calle=datos.calle.strip(), lat=datos.lat, lng=datos.lng, tipo="simulado",
                    estado=datos.estado, bateria_pct=round(random.uniform(70, 100), 1))
    plaza = st.estado.alta(sensor)
    st.sim.incorporar(sensor_id)  # si está activo, empieza libre u ocupado según la demanda de ahora
    return plaza.a_dict()


@router.patch("/api/sensores/{sensor_id}")
async def editar_sensor(sensor_id: str, datos: SensorCambios, request: Request) -> dict[str, Any]:
    st = _st(request)
    if (datos.lat is None) != (datos.lng is None):
        raise _error(422, "Para mover un sensor hacen falta la latitud y la longitud.")
    if datos.lat is not None:
        _comprobar_sitio(st, datos.lat, datos.lng)
    if datos.estado == "baja" and sensor_id == st.ajustes.sensor_fisico_id:
        raise _error(409, f"{sensor_id} es el sensor del Arduino (SENSOR_FISICO_ID en .env): no se puede dar de baja.")
    antes = st.estado.plazas.get(sensor_id)
    estaba_activo = antes is not None and antes.estado == "activo"
    sensor = st.estado.editar(sensor_id, calle=datos.calle.strip() if datos.calle else None,
                              lat=datos.lat, lng=datos.lng, estado=datos.estado)
    if sensor is None:
        raise _error(404, f"No existe el sensor {sensor_id}.")
    if sensor.estado != "activo":
        st.sim.sin_senal.discard(sensor_id)  # fuera de servicio: su fallo simulado deja de contar
    elif not estaba_activo:
        st.sim.incorporar(sensor_id)         # vuelve al servicio: empieza según la demanda
    st.alertas.revisar()
    st.hub.emitir(ADMIN, "simulador", st.sim.info())
    plaza = st.estado.plazas.get(sensor_id)
    return plaza.a_dict() if plaza else {**_sensor_dict(sensor)}


class Forzar(BaseModel):
    ocupada: bool


@router.post("/api/sensores/{sensor_id}/forzar")
async def forzar(sensor_id: str, datos: Forzar, request: Request) -> dict[str, Any]:
    """Ocupar o liberar a mano una plaza simulada (la física la decide el Arduino)."""
    st = _st(request)
    plaza = st.estado.plazas.get(sensor_id)
    if plaza is None:
        raise _error(404, f"No existe el sensor {sensor_id}.")
    if plaza.tipo != "simulado":
        raise _error(409, "La plaza física la decide el Arduino: no se puede forzar desde aquí.")
    if plaza.estado != "activo":
        raise _error(409, "Está en mantenimiento: actívala antes.")
    if sensor_id in st.sim.sin_senal:
        raise _error(409, "Tiene un fallo simulado: repárala antes.")
    st.sim.forzar(sensor_id, datos.ocupada)
    return plaza.a_dict()


class Fallo(BaseModel):
    fallo: bool


@router.post("/api/sensores/{sensor_id}/fallo")
async def fallo(sensor_id: str, datos: Fallo, request: Request) -> dict[str, Any]:
    """Simular que un sensor deja de dar señal (para probar las alertas) o repararlo."""
    st = _st(request)
    if not st.sim.fallar(sensor_id, datos.fallo):
        raise _error(409, "Solo se pueden simular fallos en plazas simuladas que estén activas.")
    if not datos.fallo:
        st.alertas.revisar()
    info = st.sim.info()
    st.hub.emitir(ADMIN, "simulador", info)
    return info


# ---------- Simulador ----------
class Controles(BaseModel):
    activo: bool | None = None
    velocidad: float | None = Field(default=None, ge=1, le=600)
    hora_punta: bool | None = None


@router.post("/api/simulador")
async def simulador(datos: Controles, request: Request) -> dict[str, Any]:
    st = _st(request)
    info = st.sim.configurar(activo=datos.activo, velocidad=datos.velocidad, hora_punta=datos.hora_punta)
    st.hub.emitir(ADMIN, "simulador", info)
    return info


@router.post("/api/simulador/azar")
async def al_azar(datos: Forzar, request: Request) -> dict[str, Any]:
    """Ocupa o libera una plaza simulada cualquiera (útil en la demo para ver el aviso del mapa)."""
    st = _st(request)
    sensor_id = st.sim.al_azar(datos.ocupada)
    if sensor_id is None:
        raise _error(409, f"No queda ninguna plaza simulada {'libre' if datos.ocupada else 'ocupada'}.")
    return st.estado.plazas[sensor_id].a_dict()


@router.post("/api/demo/reset")
async def reset(request: Request) -> dict[str, Any]:
    return reset_demo(_st(request))


# ---------- Arduino ----------
class Comando(BaseModel):
    comando: str = Field(min_length=1, max_length=1)


@router.post("/api/placa/comando")
async def comando(datos: Comando, request: Request) -> dict[str, Any]:
    """Manda un carácter a la placa (entre dos vueltas del sondeo) y devuelve su respuesta ya traducida."""
    try:
        intercambio = await _st(request).placa.enviar(datos.comando)
    except ValueError as e:
        raise _error(422, str(e)) from None
    except PlacaNoDisponible as e:
        raise _error(409, str(e)) from None
    except TimeoutError:
        raise _error(504, "La placa no ha contestado a tiempo.") from None
    return intercambio.a_dict()


@router.post("/api/placa/buscar")
async def buscar_placa(request: Request) -> dict[str, Any]:
    st = _st(request)
    st.placa.buscar_ahora()
    return st.placa.info()


class ManoVirtual(BaseModel):
    distancia_cm: int | None = Field(default=None, ge=0, le=300)   # None = coches automáticos


@router.post("/api/placa/virtual")
async def mano_virtual(datos: ManoVirtual, request: Request) -> dict[str, Any]:
    """Ensayar sin Arduino: fija lo que «mide» la placa virtual (una mano encima = pocos cm).

    Solo con la placa virtual en marcha: lo que sale de ella va etiquetado como VIRTUAL en toda la
    web. Con el Arduino enchufado no hace nada, porque la plaza física la decide el sensor de verdad.
    """
    st = _st(request)
    if not st.placa.info().get("virtual"):
        raise _error(409, "La placa virtual no está en marcha: con el Arduino enchufado, pon la mano de verdad.")
    st.placa.fijar_mano(datos.distancia_cm)
    return {"distancia_cm": datos.distancia_cm}


# ---------- Modo pitch ----------
@router.get("/api/pitch")
async def pitch_kpis(request: Request, desde: str = Query(max_length=40)) -> dict[str, Any]:
    """Aparcamientos de la demo desde `desde` (ISO 8601) y los KPIs estimados que salen de ellos.

    Los minutos y el CO₂ son null mientras falte algún supuesto en app/kpis.py.
    """
    try:
        momento = datetime.fromisoformat(desde)
    except ValueError:
        raise _error(422, "«desde» tiene que ser una fecha ISO 8601.") from None
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=_st(request).ajustes.zona)
    vueltas = await asyncio.to_thread(kpis.contar_aparcamientos, momento)
    return {"desde": iso(momento), "aparcamientos": vueltas, **kpis.estimar(vueltas)}


# ---------- Alertas ----------
class AjusteAlertas(BaseModel):
    minutos: float = Field(ge=1, le=120)


@router.get("/api/alertas")
async def alertas(request: Request) -> dict[str, Any]:
    return _st(request).alertas.info()


@router.put("/api/alertas/ajuste")
async def ajuste_alertas(datos: AjusteAlertas, request: Request) -> dict[str, Any]:
    st = _st(request)
    st.alertas.fijar_minutos(datos.minutos)
    return st.alertas.info()


# ---------- Leads ----------
class LeadNuevo(BaseModel):
    ayuntamiento: str = Field(min_length=2, max_length=120)
    nombre: str = Field(min_length=2, max_length=120)
    cargo: str = Field(default="", max_length=120)
    email: str = Field(max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    telefono: str = Field(default="", max_length=40)
    plazas_estimadas: int | None = Field(default=None, ge=1, le=1_000_000)
    notas: str = Field(default="", max_length=4000)


class LeadCambios(BaseModel):
    estado: EstadoLead | None = None
    notas: str | None = Field(default=None, max_length=4000)


@router.get("/api/leads")
def lista_leads() -> list[dict[str, Any]]:
    return leads.listar()


@router.post("/api/leads", status_code=status.HTTP_201_CREATED)
async def nuevo_lead(datos: LeadNuevo, request: Request) -> dict[str, Any]:
    """Un ayuntamiento que ha llegado por otra vía (correo, la presentación…): se apunta a mano."""
    valores = {k: v.strip() if isinstance(v, str) else v for k, v in datos.model_dump().items()}
    lead = leads.crear(**valores, mensaje="", idioma="es")
    _st(request).hub.emitir(ADMIN, "leads", leads.contar())
    return leads.a_dict(lead)


@router.patch("/api/leads/{lead_id}")
async def editar_lead(lead_id: int, datos: LeadCambios, request: Request) -> dict[str, Any]:
    lead = leads.actualizar(lead_id, estado=datos.estado, notas=datos.notas)
    if lead is None:
        raise _error(404, "Ese lead ya no existe.")
    _st(request).hub.emitir(ADMIN, "leads", leads.contar())
    return leads.a_dict(lead)


@router.delete("/api/leads/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
async def borrar_lead(lead_id: int, request: Request) -> Response:
    if not leads.borrar(lead_id):
        raise _error(404, "Ese lead ya no existe.")
    _st(request).hub.emitir(ADMIN, "leads", leads.contar())
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- Exportar a CSV ----------
def _descarga(contenido: Any, base: str) -> StreamingResponse:
    return StreamingResponse(contenido, media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": f'attachment; filename="{nombre_archivo(base)}"',
                                      "Cache-Control": "no-store"})


@router.get("/exportar/eventos.csv")
def exportar_eventos(dias: int = Query(7, ge=0, le=3650),
                     origen: Literal["todos", "arduino", "simulados"] = "todos") -> StreamingResponse:
    """Historial de cambios libre ↔ ocupada (dias=0: todo). La columna dato_real distingue el Arduino."""
    return _descarga(eventos_csv(dias, origen), "eventos" if origen == "todos" else f"eventos_{origen}")


@router.get("/exportar/leads.csv")
def exportar_leads() -> StreamingResponse:
    return _descarga(leads_csv(), "leads")
