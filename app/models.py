"""Modelo de datos de HUECO (tablas de SQLite)."""
from __future__ import annotations

from datetime import datetime

from sqlmodel import Field, SQLModel

from .reloj import ahora

# Valores permitidos (se validan en la API)
TIPOS_SENSOR = ("fisico", "simulado")
ESTADOS_SENSOR = ("activo", "mantenimiento", "baja")
# De dónde viene un cambio de estado:
#   arduino   → la placa real          virtual  → la placa virtual (simulación de la física)
#   simulador → plazas simuladas       manual   → forzado a mano desde el admin
#   historico → historial sintético generado al arrancar (simulado)
ORIGENES = ("arduino", "virtual", "simulador", "manual", "historico")
ESTADOS_LEAD = ("nuevo", "contactado", "reunion", "cerrado")


class Sensor(SQLModel, table=True):
    """Una plaza con su sensor. La del Arduino es de tipo «fisico»; el resto, «simulado»."""

    id: str = Field(primary_key=True, max_length=20)   # p. ej. HUE-001
    calle: str = Field(index=True)
    lat: float
    lng: float
    tipo: str = "simulado"
    estado: str = "activo"                              # activo | mantenimiento | baja
    ocupada: bool | None = None                         # None = todavía sin dato
    distancia_cm: int | None = None                     # solo la física; dato informativo
    bateria_pct: float | None = None                    # simulada (el prototipo va por USB)
    cargando: bool = False                              # placa solar cargando (simulado)
    ultimo_ping: datetime | None = None                 # última vez que dio señal
    ultimo_cambio: datetime | None = None               # último cambio libre ↔ ocupada
    creado_en: datetime = Field(default_factory=ahora)


class Evento(SQLModel, table=True):
    """Cambio de estado de una plaza. Solo se guardan los cambios, no cada lectura."""

    id: int | None = Field(default=None, primary_key=True)
    sensor_id: str = Field(foreign_key="sensor.id", index=True)
    ts: datetime = Field(default_factory=ahora, index=True)
    ocupada: bool
    origen: str = Field(index=True)
    distancia_cm: int | None = None


class Lead(SQLModel, table=True):
    """Ayuntamiento que pide un piloto desde la landing."""

    id: int | None = Field(default=None, primary_key=True)
    ayuntamiento: str
    nombre: str
    cargo: str = ""
    email: str
    telefono: str = ""
    plazas_estimadas: int | None = None
    mensaje: str = ""
    idioma: str = "es"
    estado: str = Field(default="nuevo", index=True)    # nuevo | contactado | reunion | cerrado
    notas: str = ""
    creado_en: datetime = Field(default_factory=ahora)
    actualizado_en: datetime = Field(default_factory=ahora)


class Alerta(SQLModel, table=True):
    """Aviso para el admin (p. ej. un sensor que lleva X minutos sin dar señal)."""

    id: int | None = Field(default=None, primary_key=True)
    sensor_id: str = Field(foreign_key="sensor.id", index=True)
    tipo: str                                           # sin_datos | bateria
    mensaje: str
    creada_en: datetime = Field(default_factory=ahora)
    resuelta_en: datetime | None = None


class Ajuste(SQLModel, table=True):
    """Valores editables desde el admin que se conservan entre reinicios."""

    clave: str = Field(primary_key=True)
    valor: str
