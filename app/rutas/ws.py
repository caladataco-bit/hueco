"""WebSocket: el navegador recibe la foto completa al conectar y, después, cada cambio."""
from __future__ import annotations

from fastapi import APIRouter, WebSocket

from ..panel import foto_admin, foto_publica
from ..sesion import es_admin
from ..tiempo_real import ADMIN, PUBLICO

router = APIRouter()

NO_AUTORIZADO = 4401  # código de cierre propio: el navegador del admin vuelve a la página de entrar


@router.websocket("/ws")
async def ws_publico(websocket: WebSocket) -> None:
    await websocket.accept()
    st = websocket.app.state
    await st.hub.atender(websocket, {PUBLICO}, [("snapshot", foto_publica(st))])


@router.websocket("/ws/admin")
async def ws_admin(websocket: WebSocket) -> None:
    """Canal del admin: lo público más el log serie, las lecturas, el simulador, las alertas y los leads."""
    await websocket.accept()
    if not es_admin(websocket):
        await websocket.close(code=NO_AUTORIZADO, reason="Inicia sesión en /admin/entrar")
        return
    st = websocket.app.state
    await st.hub.atender(websocket, {PUBLICO, ADMIN},
                         [("snapshot", foto_publica(st)), ("admin", foto_admin(st))])
