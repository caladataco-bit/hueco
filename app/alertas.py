"""Alertas: avisan si un sensor activo lleva más de X minutos sin dar señal.

- X se cambia desde el admin y se guarda en la BD (tabla Ajuste); por defecto, ALERTA_SIN_DATOS_MIN.
- Cuando salta una alerta, la plaza pasa a «sin dato» en los mapas: si el sensor no habla, ya no
  se sabe si está libre u ocupada.
- Cuando el sensor vuelve a dar señal, la alerta se cierra sola. Si se pone en mantenimiento o se
  da de baja, también.
- Si el servidor se ha parado (el portátil se ha dormido), nadie ha podido dar señal en ese rato: el
  silencio se cuenta desde que vuelve, para no acusar a todos los sensores a la vez al abrir la tapa.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from sqlmodel import col, select

from .db import sesion
from .estado import EstadoPlazas
from .models import Ajuste, Alerta
from .reloj import ahora, iso
from .tiempo_real import ADMIN, Hub

log = logging.getLogger("hueco.alertas")

CLAVE_MINUTOS = "alerta_sin_datos_min"
MIN_MINUTOS, MAX_MINUTOS = 1.0, 120.0
TIPO = "sin_datos"


def _minutos_validos(minutos: float) -> float:
    return round(min(max(float(minutos), MIN_MINUTOS), MAX_MINUTOS), 1)


def _a_dict(a: Alerta) -> dict[str, Any]:
    return {"id": a.id, "sensor_id": a.sensor_id, "tipo": a.tipo, "mensaje": a.mensaje,
            "creada_en": iso(a.creada_en), "resuelta_en": iso(a.resuelta_en)}


class VigilanteAlertas:
    def __init__(self, estado: EstadoPlazas, hub: Hub, minutos_por_defecto: float) -> None:
        self.estado, self.hub = estado, hub
        self.minutos = self._leer_minutos(minutos_por_defecto)
        self._visto: dict[str, datetime] = {}  # sensores que aún no han dado señal: desde cuándo se miran
        self._despierto_desde: datetime | None = None  # vuelta tras la última pausa del servidor

    # ---------- Ajuste: X minutos ----------
    @staticmethod
    def _leer_minutos(por_defecto: float) -> float:
        with sesion() as s:
            guardado = s.get(Ajuste, CLAVE_MINUTOS)
        try:
            return _minutos_validos(float(guardado.valor)) if guardado else _minutos_validos(por_defecto)
        except ValueError:
            return _minutos_validos(por_defecto)

    def fijar_minutos(self, minutos: float) -> float:
        self.minutos = _minutos_validos(minutos)
        with sesion() as s:
            s.merge(Ajuste(clave=CLAVE_MINUTOS, valor=str(self.minutos)))
            s.commit()
        self.revisar()
        self.hub.emitir(ADMIN, "alertas", self.info())
        return self.minutos

    # ---------- Consultas ----------
    def abiertas(self) -> list[dict[str, Any]]:
        with sesion() as s:
            filas = s.exec(select(Alerta).where(col(Alerta.resuelta_en).is_(None))
                           .order_by(col(Alerta.creada_en).desc())).all()
        return [_a_dict(a) for a in filas]

    def recientes(self, cuantas: int = 15) -> list[dict[str, Any]]:
        with sesion() as s:
            filas = s.exec(select(Alerta).where(col(Alerta.resuelta_en).is_not(None))
                           .order_by(col(Alerta.resuelta_en).desc()).limit(cuantas)).all()
        return [_a_dict(a) for a in filas]

    def info(self) -> dict[str, Any]:
        return {"minutos": self.minutos, "abiertas": self.abiertas(), "recientes": self.recientes()}

    # ---------- Pausas del servidor (portátil dormido) ----------
    def tras_pausa(self, momento: datetime | None = None) -> None:
        """El servidor ha estado parado: ni los simulados ni el Arduino han podido dar señal. Cada
        sensor tiene X minutos desde ahora para volver a hablar; las alertas que ya estaban abiertas
        siguen abiertas hasta que su sensor hable de verdad."""
        self._despierto_desde = momento or ahora()

    # ---------- La revisión (cada pocos segundos) ----------
    def revisar(self, momento: datetime | None = None) -> bool:
        """Abre las alertas de los sensores mudos y cierra las de los que han vuelto. True si cambió algo."""
        momento = momento or ahora()
        limite = timedelta(minutes=self.minutos)
        cambios = False
        with sesion() as s:
            abiertas = {a.sensor_id: a for a in s.exec(
                select(Alerta).where(Alerta.tipo == TIPO, col(Alerta.resuelta_en).is_(None))).all()}
            mudos: list[str] = []
            for plaza in list(self.estado.plazas.values()):
                alerta = abiertas.pop(plaza.id, None)
                if plaza.estado != "activo":  # en mantenimiento no se vigila
                    if alerta is not None:
                        alerta.resuelta_en = momento
                        s.add(alerta)
                        cambios = True
                    continue
                if plaza.ultimo_ping is None:
                    visto = self._visto.setdefault(plaza.id, momento)
                else:
                    self._visto.pop(plaza.id, None)
                    visto = plaza.ultimo_ping
                callado = momento - visto > limite  # de verdad lleva X min sin hablar
                # Tras una pausa del servidor, el silencio se cuenta desde la vuelta
                desde = max(visto, self._despierto_desde) if self._despierto_desde else visto
                if alerta is None and momento - desde > limite:
                    minutos = f"{self.minutos:g}".replace(".", ",")
                    s.add(Alerta(sensor_id=plaza.id, tipo=TIPO, creada_en=momento,
                                 mensaje=f"{plaza.id} ({plaza.calle}) lleva más de {minutos} min sin dar señal."))
                    mudos.append(plaza.id)
                    cambios = True
                elif alerta is not None and not callado:
                    alerta.resuelta_en = momento
                    s.add(alerta)
                    cambios = True
            for alerta in abiertas.values():  # sensores dados de baja: su alerta ya no tiene sentido
                alerta.resuelta_en = momento
                s.add(alerta)
                cambios = True
            s.commit()
        for sensor_id in mudos:
            log.warning("Alerta: %s lleva más de %g min sin dar señal", sensor_id, self.minutos)
            self.estado.sin_dato(sensor_id)  # si no habla, ya no se sabe si está libre u ocupada
        if cambios:
            self.hub.emitir(ADMIN, "alertas", self.info())
        return cambios

    def resolver_todas(self) -> None:
        """Para el «reset demo»: se cierran todas y se empieza a contar de nuevo."""
        momento = ahora()
        with sesion() as s:
            for alerta in s.exec(select(Alerta).where(col(Alerta.resuelta_en).is_(None))).all():
                alerta.resuelta_en = momento
                s.add(alerta)
            s.commit()
        self._visto.clear()
        self.hub.emitir(ADMIN, "alertas", self.info())
