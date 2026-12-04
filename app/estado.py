"""Estado en vivo de las plazas.

Es el ÚNICO sitio que cambia el estado de una plaza. Lo usan el simulador, la conexión con el
Arduino y el admin, así que todos los cambios siguen el mismo camino:
  1. se actualiza la copia en memoria (para contestar rápido a la web),
  2. se guarda un Evento y se actualiza el Sensor en la BD,
  3. se avisa a los navegadores por WebSocket.

Aquí NO se decide si una plaza está libre u ocupada: solo se registra lo que dice su fuente
(el Arduino para la plaza física; el simulador para las demás).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlmodel import select

from .db import sesion
from .models import Evento, Sensor
from .reloj import ahora, iso
from .tiempo_real import PUBLICO, Hub


@dataclass
class Plaza:
    """Copia en memoria de un Sensor."""

    id: str
    calle: str
    lat: float
    lng: float
    tipo: str
    estado: str
    ocupada: bool | None
    distancia_cm: int | None
    bateria_pct: float | None
    cargando: bool
    ultimo_ping: datetime | None
    ultimo_cambio: datetime | None
    origen: str | None = None  # de dónde vino el último dato (arduino, virtual, simulador, manual…)

    @property
    def fisica(self) -> bool:
        return self.tipo == "fisico"

    @classmethod
    def desde_sensor(cls, s: Sensor) -> Plaza:
        return cls(id=s.id, calle=s.calle, lat=s.lat, lng=s.lng, tipo=s.tipo, estado=s.estado,
                   ocupada=s.ocupada, distancia_cm=s.distancia_cm, bateria_pct=s.bateria_pct,
                   cargando=s.cargando, ultimo_ping=s.ultimo_ping, ultimo_cambio=s.ultimo_cambio)

    def a_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "calle": self.calle, "lat": self.lat, "lng": self.lng,
            "tipo": self.tipo, "estado": self.estado, "ocupada": self.ocupada,
            "distancia_cm": self.distancia_cm,
            "bateria_pct": None if self.bateria_pct is None else round(self.bateria_pct),
            "cargando": self.cargando,
            "ultimo_ping": iso(self.ultimo_ping), "ultimo_cambio": iso(self.ultimo_cambio),
            "origen": self.origen,
        }


class EstadoPlazas:
    def __init__(self, hub: Hub) -> None:
        self.hub = hub
        self.plazas: dict[str, Plaza] = {}

    def cargar(self) -> None:
        """Lee de la BD todos los sensores que no están dados de baja."""
        with sesion() as s:
            sensores = s.exec(select(Sensor).where(Sensor.estado != "baja")).all()
        self.plazas = {x.id: Plaza.desde_sensor(x) for x in sensores}
        for plaza in self.plazas.values():
            if plaza.fisica:
                # Lo guardado de la sesión anterior puede estar viejo: hasta que el Arduino (o la
                # placa virtual) conteste, la plaza física queda «sin dato», nunca inventada.
                plaza.ocupada = plaza.distancia_cm = None
                plaza.ultimo_ping = None  # las alertas cuentan desde este arranque, no desde el anterior

    # ---------- Consultas ----------
    def lista(self) -> list[dict[str, Any]]:
        return [p.a_dict() for p in self.plazas.values()]

    def resumen(self) -> dict[str, Any]:
        """Totales para los contadores: libres, ocupadas y libres por calle."""
        activas = [p for p in self.plazas.values() if p.estado == "activo"]
        libres = sum(1 for p in activas if p.ocupada is False)
        ocupadas = sum(1 for p in activas if p.ocupada is True)
        por_calle: dict[str, dict[str, int]] = {}
        for p in activas:
            calle = por_calle.setdefault(p.calle, {"libres": 0, "total": 0})
            calle["total"] += 1
            calle["libres"] += p.ocupada is False
        return {
            "total": len(activas), "libres": libres, "ocupadas": ocupadas,
            "sin_dato": len(activas) - libres - ocupadas,
            "por_calle": [{"calle": c, **v} for c, v in sorted(por_calle.items())],
            "hora": iso(ahora()),
        }

    # ---------- Cambios ----------
    def registrar(self, sensor_id: str, ocupada: bool, origen: str,
                  distancia_cm: int | None = None, momento: datetime | None = None) -> bool:
        """Registra lo que dice la fuente de una plaza. Devuelve True si cambió libre ↔ ocupada.

        Si el estado no cambia, solo se anota que el sensor ha dado señal (sin tocar la BD).
        """
        plaza = self.plazas.get(sensor_id)
        if plaza is None or plaza.estado != "activo":
            return False
        momento = momento or ahora()
        plaza.ultimo_ping = momento
        distancia_nueva = distancia_cm is not None and distancia_cm != plaza.distancia_cm
        if distancia_cm is not None:
            plaza.distancia_cm = distancia_cm
        if plaza.ocupada == ocupada and plaza.origen == origen:
            if distancia_nueva and plaza.fisica:
                # La distancia del sensor físico se enseña en directo, solo como dato
                self.hub.emitir(PUBLICO, "plaza", plaza.a_dict())
            return False

        cambio = plaza.ocupada != ocupada
        plaza.ocupada, plaza.origen = ocupada, origen
        if cambio:
            plaza.ultimo_cambio = momento
        with sesion() as s:
            if cambio:
                s.add(Evento(sensor_id=sensor_id, ts=momento, ocupada=ocupada, origen=origen,
                             distancia_cm=distancia_cm))
            sensor = s.get(Sensor, sensor_id)
            if sensor is not None:
                sensor.ocupada, sensor.ultimo_ping = ocupada, momento
                sensor.distancia_cm = plaza.distancia_cm
                if cambio:
                    sensor.ultimo_cambio = momento
                s.add(sensor)
            s.commit()

        self.hub.emitir(PUBLICO, "plaza", plaza.a_dict())
        if cambio:
            self.hub.emitir(PUBLICO, "resumen", self.resumen())
        return cambio

    def sin_dato(self, sensor_id: str) -> None:
        """La fuente de la plaza ha dejado de contestar: ya no se sabe si está libre u ocupada."""
        plaza = self.plazas.get(sensor_id)
        if plaza is None or plaza.ocupada is None:
            return
        plaza.ocupada = plaza.distancia_cm = None
        with sesion() as s:
            sensor = s.get(Sensor, sensor_id)
            if sensor is not None:
                sensor.ocupada = sensor.distancia_cm = None
                s.add(sensor)
                s.commit()
        self.hub.emitir(PUBLICO, "plaza", plaza.a_dict())
        self.hub.emitir(PUBLICO, "resumen", self.resumen())

    # ---------- Alta, edición y baja de sensores (desde el admin) ----------
    def editar(self, sensor_id: str, *, calle: str | None = None, lat: float | None = None,
               lng: float | None = None, estado: str | None = None) -> Sensor | None:
        """Cambia los datos de un sensor (nunca su ocupación), lo guarda y avisa a los mapas.

        estado: «activo», «mantenimiento» (sale del recuento: en el mapa, sin dato) o «baja» (sale
        del mapa; sus eventos se conservan y se puede reactivar).
        """
        with sesion() as s:
            sensor = s.get(Sensor, sensor_id)
            if sensor is None:
                return None
            if calle is not None:
                sensor.calle = calle
            if lat is not None and lng is not None:
                sensor.lat, sensor.lng = lat, lng
            if estado is not None:
                sensor.estado = estado
            s.add(sensor)
            s.commit()

        plaza = self.plazas.get(sensor_id)
        if sensor.estado == "baja":
            if plaza is not None:
                del self.plazas[sensor_id]
                self.hub.emitir(PUBLICO, "plaza", {"id": sensor_id, "estado": "baja"})
                self.hub.emitir(PUBLICO, "resumen", self.resumen())
            return sensor
        if plaza is None:  # estaba de baja y vuelve: entra «sin dato» hasta su primera lectura
            plaza = Plaza.desde_sensor(sensor)
            plaza.ocupada = plaza.distancia_cm = plaza.ultimo_ping = None
            self.plazas[sensor_id] = plaza
        else:
            plaza.calle, plaza.lat, plaza.lng, plaza.estado = sensor.calle, sensor.lat, sensor.lng, sensor.estado
        self.hub.emitir(PUBLICO, "plaza", plaza.a_dict())
        self.hub.emitir(PUBLICO, "resumen", self.resumen())
        return sensor

    def alta(self, sensor: Sensor) -> Plaza:
        """Un sensor recién dado de alta entra en el mapa, «sin dato» hasta que dé su primera lectura."""
        with sesion() as s:
            s.add(sensor)
            s.commit()
        plaza = Plaza.desde_sensor(sensor)
        self.plazas[sensor.id] = plaza
        self.hub.emitir(PUBLICO, "plaza", plaza.a_dict())
        self.hub.emitir(PUBLICO, "resumen", self.resumen())
        return plaza

    def guardar_latidos(self) -> None:
        """Pasa a la BD lo que solo estaba en memoria: último ping, distancia y batería."""
        if not self.plazas:
            return
        with sesion() as s:
            for plaza in self.plazas.values():
                sensor = s.get(Sensor, plaza.id)
                if sensor is None:
                    continue
                sensor.ultimo_ping = plaza.ultimo_ping
                sensor.distancia_cm = plaza.distancia_cm
                sensor.bateria_pct = plaza.bateria_pct
                sensor.cargando = plaza.cargando
                s.add(sensor)
            s.commit()
