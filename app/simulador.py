"""Simulador de las plazas que no tienen sensor físico.

Modelo sencillo y explicable. Todos los números son INVENTADOS para la demo, no son datos reales:

- La «demanda» es la ocupación media esperada a cada hora (curva típica de barrio, con picos
  por la mañana y por la tarde-noche). En «hora punta» se fuerza al 95 %.
- Cada plaza alterna entre ocupada y libre. Una ocupación dura, de media, lo que toca según la
  hora de llegada (de madrugada, horas; de día, menos de una hora), con algo de azar (lognormal).
- Lo que una plaza dura libre se calcula para que, a la larga, el % del tiempo ocupada coincida
  con la demanda:  libre_media = ocupada_media · (1 − demanda) / demanda.
- La velocidad acelera los cambios (las duraciones se dividen entre la velocidad), pero la
  demanda sigue la hora real, así que el mapa siempre cuadra con el reloj.
"""
from __future__ import annotations

import asyncio
import logging
import math
import random
import time
import zlib
from datetime import datetime, timedelta
from typing import Any

from .estado import EstadoPlazas, Plaza
from .reloj import ahora

log = logging.getLogger("hueco.simulador")

# Ocupación esperada por hora del día (0 a 23 h). Inventada para la simulación.
DEMANDA_LABORABLE = [0.78, 0.79, 0.80, 0.80, 0.80, 0.79, 0.76, 0.72, 0.74, 0.80, 0.84, 0.86,
                     0.85, 0.83, 0.80, 0.79, 0.82, 0.86, 0.90, 0.92, 0.90, 0.88, 0.85, 0.81]
DEMANDA_FINDE = [0.84, 0.86, 0.86, 0.85, 0.83, 0.82, 0.80, 0.77, 0.74, 0.74, 0.78, 0.83,
                 0.86, 0.86, 0.84, 0.82, 0.83, 0.86, 0.89, 0.92, 0.93, 0.93, 0.91, 0.88]
DEMANDA_HORA_PUNTA = 0.95
VELOCIDAD_MIN, VELOCIDAD_MAX = 1.0, 600.0

# Salida y puesta del sol aproximadas en Valencia (hora local) por mes, para la batería solar
SOL_POR_MES = {1: (8.3, 17.9), 2: (7.9, 18.4), 3: (7.3, 19.0), 4: (7.5, 20.5), 5: (6.9, 21.0),
               6: (6.6, 21.4), 7: (6.8, 21.4), 8: (7.2, 20.9), 9: (7.7, 20.1), 10: (8.2, 19.3),
               11: (7.8, 17.9), 12: (8.2, 17.7)}
CARGA_SOLAR_PCT_H = 4.0   # lo que carga a pleno sol, sin sombra (% por hora)
CONSUMO_PCT_H = 0.6       # lo que gasta el sensor (% por hora)


def demanda(momento: datetime, hora_punta: bool = False) -> float:
    """Ocupación media esperada en ese momento (de 0 a 1)."""
    if hora_punta:
        return DEMANDA_HORA_PUNTA
    curva = DEMANDA_FINDE if momento.weekday() >= 5 else DEMANDA_LABORABLE
    h = momento.hour + momento.minute / 60
    a, b = curva[int(h) % 24], curva[(int(h) + 1) % 24]
    return a + (b - a) * (h - int(h))  # interpolación: sin saltos al cambiar de hora


def ocupacion_media_min(momento: datetime) -> float:
    """Cuánto dura de media una ocupación que empieza a esa hora (minutos)."""
    if momento.hour < 7:
        return 420   # quien aparca de madrugada suele ser residente
    if momento.hour < 10:
        return 200   # llegadas a primera hora (trabajo)
    if momento.hour < 20:
        return 55    # recados, compras, visitas
    return 150       # cenas, ocio y residentes que vuelven


def duracion_ocupada_min(momento: datetime, rng: random.Random) -> float:
    media, sigma = ocupacion_media_min(momento), 0.6
    return max(4.0, rng.lognormvariate(math.log(media) - sigma**2 / 2, sigma))


def duracion_libre_min(momento: datetime, rng: random.Random, hora_punta: bool = False) -> float:
    p = demanda(momento, hora_punta)
    return max(0.5, rng.expovariate(p / (ocupacion_media_min(momento) * (1 - p))))


def factor_solar(momento: datetime) -> float:
    """Cuánto sol hay (0 de noche, 1 a mediodía). Aproximado."""
    salida, puesta = SOL_POR_MES[momento.month]
    h = momento.hour + momento.minute / 60
    return math.sin(math.pi * (h - salida) / (puesta - salida)) if salida < h < puesta else 0.0


def generar_historial(ids: list[str], desde: datetime, hasta: datetime,
                      rng: random.Random) -> tuple[list[dict[str, Any]], dict[str, tuple[bool, datetime]]]:
    """Simula a velocidad real lo que habría pasado entre dos fechas (datos SINTÉTICOS).

    Devuelve los eventos (uno inicial por plaza en `desde` y luego cada cambio) y el estado
    final de cada plaza junto con la hora de su último cambio.
    """
    eventos: list[dict[str, Any]] = []
    finales: dict[str, tuple[bool, datetime]] = {}
    for sensor_id in ids:
        momento = desde
        ocupada = rng.random() < demanda(momento)
        eventos.append({"sensor_id": sensor_id, "ts": momento, "ocupada": ocupada, "origen": "historico"})
        ultimo, primera = momento, True
        while True:
            minutos = duracion_ocupada_min(momento, rng) if ocupada else duracion_libre_min(momento, rng)
            if primera:  # al empezar, la plaza ya llevaba un rato en ese estado
                minutos, primera = minutos * rng.random(), False
            momento += timedelta(minutes=minutos)
            if momento >= hasta:
                break
            ocupada = not ocupada
            eventos.append({"sensor_id": sensor_id, "ts": momento, "ocupada": ocupada, "origen": "historico"})
            ultimo = momento
        finales[sensor_id] = (ocupada, ultimo)
    return eventos, finales


class Simulador:
    """Mueve las plazas simuladas en directo. Lo controla el admin (pausa, velocidad, hora punta)."""

    def __init__(self, estado: EstadoPlazas, velocidad: float = 15.0, activo: bool = True,
                 semilla: int | None = None) -> None:
        self.estado = estado
        self.velocidad = min(max(velocidad, VELOCIDAD_MIN), VELOCIDAD_MAX)
        self.activo = activo
        self.hora_punta = False
        self.cambios = 0                       # cambios hechos desde que arrancó
        self.sin_senal: set[str] = set()       # sensores con un fallo simulado (para probar alertas)
        self.rng = random.Random(semilla)
        self._proximo: dict[str, float] = {}   # id → instante (time.monotonic) de su próximo cambio
        self._pausa_desde: float | None = None if activo else time.monotonic()
        self._ultimo_latido = time.monotonic()

    def plazas(self) -> list[Plaza]:
        return [p for p in self.estado.plazas.values() if p.tipo == "simulado" and p.estado == "activo"]

    def _programar(self, plaza: Plaza, t: float, momento: datetime) -> None:
        minutos = (duracion_ocupada_min(momento, self.rng) if plaza.ocupada
                   else duracion_libre_min(momento, self.rng, self.hora_punta))
        self._proximo[plaza.id] = t + minutos * 60 / self.velocidad

    def preparar(self) -> None:
        """Programa el primer cambio de cada plaza, repartidos para que no cambien todas a la vez."""
        t, momento = time.monotonic(), ahora()
        for plaza in self.plazas():
            if plaza.ocupada is None:  # plaza nueva sin historial: empieza según la demanda
                self.estado.registrar(plaza.id, self.rng.random() < demanda(momento), "simulador")
            self._programar(plaza, t, momento)
            self._proximo[plaza.id] = t + (self._proximo[plaza.id] - t) * self.rng.random()

    async def bucle(self) -> None:
        """Tarea de fondo: cada cuarto de segundo cambia las plazas a las que les toca."""
        while True:
            await asyncio.sleep(0.25)
            if self.activo:
                try:
                    self.paso()
                except Exception:
                    log.exception("Fallo en el simulador")

    def paso(self, t: float | None = None) -> int:
        """Cambia las plazas cuyo momento ha llegado. Devuelve cuántas han cambiado."""
        t = time.monotonic() if t is None else t
        momento, cambiadas = ahora(), 0
        for plaza in self.plazas():
            if plaza.id in self.sin_senal:
                continue
            proximo = self._proximo.get(plaza.id)
            if proximo is None:
                self._programar(plaza, t, momento)
            elif t >= proximo:
                self.estado.registrar(plaza.id, not plaza.ocupada, "simulador")
                self._programar(plaza, t, momento)
                cambiadas += 1
        self.cambios += cambiadas
        return cambiadas

    def configurar(self, activo: bool | None = None, velocidad: float | None = None,
                   hora_punta: bool | None = None) -> dict[str, Any]:
        """Cambia los controles del simulador sin que las plazas den saltos raros."""
        t = time.monotonic()
        if activo is not None and activo != self.activo:
            if activo and self._pausa_desde is not None:
                # Al reanudar, todo se retrasa lo que ha durado la pausa (si no, cambiarían de golpe)
                pausa = t - self._pausa_desde
                self._proximo = {k: v + pausa for k, v in self._proximo.items()}
                self._pausa_desde = None
            elif not activo:
                self._pausa_desde = t
            self.activo = activo
        if velocidad is not None:
            velocidad = min(max(float(velocidad), VELOCIDAD_MIN), VELOCIDAD_MAX)
            if velocidad != self.velocidad:
                # Lo que le queda a cada plaza se reescala con la nueva velocidad
                ref = self._pausa_desde if self._pausa_desde is not None else t
                factor = self.velocidad / velocidad
                self._proximo = {k: ref + max(0.0, v - ref) * factor for k, v in self._proximo.items()}
                self.velocidad = velocidad
        if hora_punta is not None and hora_punta != self.hora_punta:
            self.hora_punta = hora_punta
            momento = ahora()
            for plaza in self.plazas():
                if not plaza.ocupada:  # las libres esperan según la nueva demanda
                    self._programar(plaza, t, momento)
        return self.info()

    def forzar(self, sensor_id: str, ocupada: bool) -> bool:
        """Libera u ocupa a mano una plaza simulada. La física no: esa la decide el Arduino."""
        plaza = self.estado.plazas.get(sensor_id)
        if plaza is None or plaza.tipo != "simulado" or plaza.estado != "activo":
            return False
        self.estado.registrar(sensor_id, ocupada, "manual")
        self._programar(plaza, time.monotonic(), ahora())
        return True

    def al_azar(self, ocupada: bool) -> str | None:
        """Ocupa (o libera) a mano una plaza simulada al azar de las que están al revés."""
        candidatas = [p for p in self.plazas() if p.ocupada is (not ocupada) and p.id not in self.sin_senal]
        if not candidatas:
            return None
        plaza = self.rng.choice(candidatas)
        self.forzar(plaza.id, ocupada)
        return plaza.id

    def incorporar(self, sensor_id: str) -> None:
        """Una plaza simulada nueva (o que vuelve) empieza según la demanda de ahora y da señal."""
        plaza = self.estado.plazas.get(sensor_id)
        if plaza is None or plaza.tipo != "simulado" or plaza.estado != "activo":
            return
        momento = ahora()
        self.estado.registrar(sensor_id, self.rng.random() < demanda(momento, self.hora_punta), "simulador")
        if plaza.bateria_pct is None:
            plaza.bateria_pct = round(self.rng.uniform(60, 100), 1)
        self._programar(plaza, time.monotonic(), momento)

    def fallar(self, sensor_id: str, fallo: bool) -> bool:
        """Simula que un sensor deja de dar señal (para probar las alertas) o lo repara."""
        plaza = self.estado.plazas.get(sensor_id)
        if plaza is None or plaza.tipo != "simulado" or plaza.estado != "activo":
            return False
        if fallo:
            self.sin_senal.add(sensor_id)
        elif sensor_id in self.sin_senal:
            self.sin_senal.discard(sensor_id)
            self.incorporar(sensor_id)  # vuelve con un estado nuevo y da señal al momento
        return True

    def reiniciar(self, velocidad: float, activo: bool) -> None:
        """Para el «reset demo»: controles como en .env, sin hora punta ni fallos, todo reprogramado."""
        t = time.monotonic()
        self.hora_punta = False
        self.sin_senal.clear()
        self.cambios = 0
        self._proximo = {}
        self.velocidad = min(max(float(velocidad), VELOCIDAD_MIN), VELOCIDAD_MAX)
        self.activo = activo
        self._pausa_desde = None if activo else t
        self._ultimo_latido = t
        self.preparar()

    def latidos(self) -> None:
        """Los sensores simulados «dan señal» y su batería solar simulada se actualiza."""
        t, momento = time.monotonic(), ahora()
        horas, self._ultimo_latido = (t - self._ultimo_latido) / 3600, t
        sol = factor_solar(momento)
        for plaza in self.plazas():
            if plaza.id in self.sin_senal:
                continue
            carga = CARGA_SOLAR_PCT_H * sol * self._sombra(plaza.id)
            bateria = plaza.bateria_pct if plaza.bateria_pct is not None else 80.0
            plaza.bateria_pct = min(100.0, max(0.0, bateria + (carga - CONSUMO_PCT_H) * horas))
            plaza.cargando = carga > 0.3
            plaza.ultimo_ping = momento

    @staticmethod
    def _sombra(sensor_id: str) -> float:
        """Cuánto sol le llega a cada sensor (0,35 a 1), fijo por sensor: hay calles con sombra."""
        return 0.35 + 0.65 * (zlib.crc32(sensor_id.encode()) % 1000) / 999

    def info(self) -> dict[str, Any]:
        return {
            "activo": self.activo, "velocidad": self.velocidad, "hora_punta": self.hora_punta,
            "demanda": round(demanda(ahora(), self.hora_punta), 2), "cambios": self.cambios,
            "plazas": len(self.plazas()), "sin_senal": sorted(self.sin_senal),
        }
