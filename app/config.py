"""Configuración de HUECO.

Todo lo que puede cambiar de un montaje a otro (puerto serie, pines, umbral, tiempos) se lee de
`.env` o de variables de entorno. Los valores por defecto coinciden con el sketch
`arduino/hueco/hueco.ino`. En `.env.example` está la lista comentada.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ = Path(__file__).resolve().parent.parent  # carpeta del proyecto


class Ajustes(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=RAIZ / ".env", env_file_encoding="utf-8", extra="ignore", env_ignore_empty=True
    )

    # --- Web ---
    url_publica: str = ""                 # URL que codifica el QR (p. ej. la del túnel). Vacía = IP local
    url_lan: str = ""                     # la pone run.py --lan (dirección en la Wi-Fi): no hace falta tocarla
    zona_horaria: str = "Europe/Madrid"

    # --- Seguridad (run.py los genera la primera vez) ---
    secret_key: str = ""
    admin_password_hash: str = ""

    # --- Datos ---
    db_ruta: str = "data/hueco.db"
    barrio_ruta: str = "data/russafa.json"
    calles_ruta: str = "data/russafa_calles.geojson"  # plano de calles propio que dibuja el mapa

    # --- Arduino: tienen que coincidir con el sketch ---
    # auto: la placa real si está enchufada; si no, la virtual · real: solo la real ·
    # virtual: nunca toca los puertos (datos simulados, siempre marcados como VIRTUAL)
    placa_modo: Literal["auto", "real", "virtual"] = "auto"
    serial_puerto: str = ""               # vacío = autodetectar probando el saludo '0' en cada puerto
    serial_baudios: int = 9600
    serial_espera_reset_s: float = 2.0    # el Uno se reinicia al abrir el puerto
    serial_timeout_s: float = 0.5         # espera máxima de cada respuesta (llega en < 0,2 s)
    polling_ms: int = 500                 # cada cuánto se pregunta '2' y '1'
    umbral_cm: int = 40                   # SOLO para dibujar la línea: el umbral lo aplica el sketch
    pin_trig: int = 8
    pin_echo: int = 9
    pin_led_verde: int = 6
    pin_led_rojo: int = 4
    sensor_fisico_id: str = "HUE-000"

    # --- Simulador ---
    sim_activo: bool = True
    sim_velocidad: float = 15.0           # veces más rápido que la realidad
    sim_dias_historial: int = 14
    sim_semilla: int | None = None        # fíjala para repetir exactamente la misma simulación

    # --- Alertas ---
    alerta_sin_datos_min: float = 5.0

    @property
    def zona(self) -> ZoneInfo:
        return ZoneInfo(self.zona_horaria)

    def ruta(self, relativa: str) -> Path:
        """Convierte una ruta del .env (relativa a la raíz del proyecto) en absoluta."""
        p = Path(relativa)
        return p if p.is_absolute() else RAIZ / p


@lru_cache
def obtener_ajustes() -> Ajustes:
    return Ajustes()
