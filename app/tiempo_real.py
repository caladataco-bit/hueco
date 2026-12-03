"""Tiempo real: reparte mensajes a los navegadores conectados por WebSocket.

Cada mensaje es JSON con la forma {"tipo": "...", "datos": ...}. Hay dos canales:
  - «publico»: estado de las plazas (mapa, landing, modo pitch)
  - «admin»:   además, el log serie, la distancia del sensor y las alertas
Cada navegador tiene su propia cola: si uno va lento, no frena a los demás.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from fastapi import WebSocket

log = logging.getLogger("hueco.tiempo_real")

PUBLICO = "publico"
ADMIN = "admin"


def _json(tipo: str, datos: Any) -> str:
    return json.dumps({"tipo": tipo, "datos": datos}, ensure_ascii=False, default=str)


class _Cliente:
    __slots__ = ("ws", "canales", "cola")

    def __init__(self, ws: WebSocket, canales: set[str]) -> None:
        self.ws = ws
        self.canales = canales
        self.cola: asyncio.Queue[str] = asyncio.Queue(maxsize=500)


class Hub:
    def __init__(self) -> None:
        self._clientes: set[_Cliente] = set()

    @property
    def conectados(self) -> int:
        return len(self._clientes)

    def emitir(self, canal: str, tipo: str, datos: Any) -> None:
        """Manda un mensaje a todos los navegadores del canal. No bloquea nunca."""
        if not self._clientes:
            return
        texto = _json(tipo, datos)
        for cliente in list(self._clientes):
            if canal not in cliente.canales:
                continue
            try:
                cliente.cola.put_nowait(texto)
            except asyncio.QueueFull:
                # Lleva cientos de mensajes sin leer: se le cierra y al reconectar recibe la foto completa
                log.warning("Un navegador no da abasto: se le desconecta")
                self._clientes.discard(cliente)
                asyncio.ensure_future(cliente.ws.close(code=1013))

    async def atender(self, ws: WebSocket, canales: set[str], iniciales: list[tuple[str, Any]]) -> None:
        """Atiende una conexión ya aceptada hasta que se cierra.

        `iniciales` se envía nada más conectar (p. ej. la foto completa del estado). El cliente
        se registra en el mismo paso, sin esperas entremedias, para no perderse ningún cambio.
        """
        cliente = _Cliente(ws, canales)
        for tipo, datos in iniciales:
            cliente.cola.put_nowait(_json(tipo, datos))
        self._clientes.add(cliente)
        envio = asyncio.create_task(self._enviar(cliente))
        try:
            while True:
                mensaje = await ws.receive()
                if mensaje["type"] == "websocket.disconnect":
                    break
                if mensaje.get("text") == "ping":  # el navegador comprueba que seguimos ahí
                    try:
                        cliente.cola.put_nowait(_json("pong", None))
                    except asyncio.QueueFull:
                        pass
        except Exception:  # conexión rota de golpe (p. ej. el móvil pierde la cobertura)
            pass
        finally:
            self._clientes.discard(cliente)
            envio.cancel()

    async def _enviar(self, cliente: _Cliente) -> None:
        try:
            while True:
                await cliente.ws.send_text(await cliente.cola.get())
        except asyncio.CancelledError:
            raise
        except Exception:  # se cerró mientras enviábamos
            self._clientes.discard(cliente)
