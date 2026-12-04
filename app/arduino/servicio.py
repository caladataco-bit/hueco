"""Puente entre la conexión con la placa (que va en su propio hilo) y la web (bucle asyncio).

La conexión avisa desde su hilo; aquí cada aviso se pasa al bucle de la web con
call_soon_threadsafe, porque el estado de las plazas y los WebSocket solo se tocan desde ahí.
"""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from ..config import Ajustes
from ..estado import EstadoPlazas
from ..tiempo_real import ADMIN, PUBLICO, Hub
from .canal import Intercambio
from .conexion import ConexionPlaca, Lectura


class ServicioPlaca:
    def __init__(self, ajustes: Ajustes, estado: EstadoPlazas, hub: Hub) -> None:
        self._bucle = asyncio.get_running_loop()
        self._estado, self._hub = estado, hub
        self.sensor_id = ajustes.sensor_fisico_id
        # El montaje, tal y como está en la configuración (para enseñarlo, no para decidir nada)
        self.montaje = {
            "baudios": ajustes.serial_baudios, "polling_ms": ajustes.polling_ms, "umbral_cm": ajustes.umbral_cm,
            "pines": {"trig": ajustes.pin_trig, "echo": ajustes.pin_echo,
                      "led_verde": ajustes.pin_led_verde, "led_rojo": ajustes.pin_led_rojo},
        }
        self.conexion = ConexionPlaca(
            modo=ajustes.placa_modo, puerto=ajustes.serial_puerto, baudios=ajustes.serial_baudios,
            espera_reset_s=ajustes.serial_espera_reset_s, timeout_s=ajustes.serial_timeout_s,
            periodo_s=ajustes.polling_ms / 1000, umbral_cm=ajustes.umbral_cm, oyente=self,
        )

    def arrancar(self) -> None:
        self.conexion.arrancar()

    async def parar(self) -> None:
        await asyncio.to_thread(self.conexion.parar)

    def info(self) -> dict[str, Any]:
        """Todo el estado de la conexión (para el admin)."""
        info = {**self.conexion.info(), "sensor_id": self.sensor_id, "montaje": self.montaje}
        # Mano virtual (ensayo sin placa): lo que «mide» la placa virtual; None = coches automáticos
        info["mano_cm"] = self.conexion.virtual.distancia_fija if info["virtual"] else None
        return info

    def publico(self) -> dict[str, Any]:
        """Lo que necesita saber el público: si la plaza física está en directo o es virtual."""
        info = self.conexion.info()
        return {"sensor_id": self.sensor_id, "conexion": info["conexion"], "virtual": info["virtual"],
                "en_directo": info["en_directo"], "sin_senal": info["sin_senal"]}

    def notas(self) -> list[dict[str, Any]]:
        """Las últimas líneas del log serie (para el panel del Arduino)."""
        return self.conexion.notas()

    def fijar_mano(self, cm: int | None) -> None:
        """Mano virtual (ensayo sin placa): la placa virtual pasa a «medir» cm; None = coches automáticos.
        Solo con la placa virtual en marcha (lo comprueba la ruta). Avisa al panel del cambio."""
        self.conexion.virtual.fijar_distancia(cm)
        self._avisar_estado()

    def buscar_ahora(self) -> None:
        """Vuelve a probar los puertos que fallaron (botón «Buscar placa» del admin)."""
        self.conexion.buscar_ahora()

    async def enviar(self, comando: str, espera_s: float = 6.0) -> Intercambio:
        """Comando manual desde el admin: se manda entre dos vueltas del sondeo."""
        return await asyncio.wait_for(asyncio.wrap_future(self.conexion.enviar(comando)), espera_s)

    # ---------- Avisos de la conexión (llegan desde su hilo) ----------
    def lectura(self, lectura: Lectura) -> None:
        self._al_bucle(self._aplicar_lectura, lectura)

    def sin_senal(self, motivo: str) -> None:
        self._al_bucle(self._estado.sin_dato, self.sensor_id)

    def estado(self, info: dict[str, Any]) -> None:
        self._al_bucle(self._avisar_estado)

    def nota(self, nota: dict[str, Any]) -> None:
        self._al_bucle(self._hub.emitir, ADMIN, "serie", nota)

    def _al_bucle(self, funcion: Callable[..., Any], *args: Any) -> None:
        try:
            self._bucle.call_soon_threadsafe(funcion, *args)
        except RuntimeError:  # la web ya se ha cerrado
            pass

    # ---------- Ya en el bucle de la web ----------
    def _aplicar_lectura(self, lectura: Lectura) -> None:
        # La ocupación la decide la placa (OCUPADA); la distancia va solo como dato
        origen = "virtual" if lectura.virtual else "arduino"
        self._estado.registrar(self.sensor_id, lectura.ocupada, origen, lectura.distancia_cm, lectura.momento)
        self._hub.emitir(ADMIN, "lectura", lectura.a_dict())

    def _avisar_estado(self) -> None:
        # El admin recibe los dos mensajes (está en los dos canales): por eso se llaman distinto
        self._hub.emitir(ADMIN, "conexion", self.info())
        self._hub.emitir(PUBLICO, "placa", self.publico())
