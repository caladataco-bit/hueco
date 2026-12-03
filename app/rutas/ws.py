"""WebSocket: el navegador recibe la foto completa al conectar y, después, cada cambio."""
from __future__ import annotations

from fastapi import APIRouter, WebSocket

from ..tiempo_real import PUBLICO

router = APIRouter()


@router.websocket("/ws")
async def ws_publico(websocket: WebSocket) -> None:
    await websocket.accept()
    st = websocket.app.state
    foto = {"plazas": st.estado.lista(), "resumen": st.estado.resumen(), "placa": st.placa.publico()}
    await st.hub.atender(websocket, {PUBLICO}, [("snapshot", foto)])
