"""Sesión del admin: contraseña hasheada en .env y cookie de sesión firmada.

- La contraseña nunca se guarda en claro: en .env solo está su hash scrypt (ADMIN_PASSWORD_HASH).
- Al entrar se crea una sesión: una cookie firmada con SECRET_KEY que caduca a las 12 horas, no
  se puede leer desde JavaScript (HttpOnly) y no viaja en peticiones de otras webs (SameSite=Strict).
- La sesión guarda una «huella» del hash de la contraseña: si la cambias (`python3 run.py password`),
  las sesiones abiertas dejan de valer en cuanto reinicias la web.
- Contra la fuerza bruta: tras 5 fallos seguidos desde la misma IP hay que esperar (30 s, y el doble
  con cada fallo más).
- Contra CSRF: además de SameSite, lo que cambia algo tiene que venir de esta misma web (Origin).
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import math
import secrets
import time
from urllib.parse import urlsplit

from fastapi import HTTPException, Request, status
from starlette.middleware.sessions import SessionMiddleware
from starlette.requests import HTTPConnection
from starlette.types import ASGIApp, Receive, Scope, Send

from .config import Ajustes, obtener_ajustes

log = logging.getLogger("hueco.sesion")

COOKIE = "hueco_sesion"
DURACION_S = 12 * 3600
MAX_FALLOS = 5            # fallos seguidos antes de tener que esperar
ESPERA_BASE_S = 30
ESPERA_MAX_S = 15 * 60

_clave_temporal: str | None = None


def clave_sesion() -> str:
    """La clave que firma las cookies (SECRET_KEY). Si falta, una temporal (y se avisa)."""
    global _clave_temporal
    clave = obtener_ajustes().secret_key
    if clave:
        return clave
    if _clave_temporal is None:
        _clave_temporal = secrets.token_urlsafe(48)
        log.warning("SECRET_KEY está vacía en .env: uso una clave temporal y las sesiones del admin "
                    "se pierden al reiniciar. Arranca con «python3 run.py» para que la genere.")
    return _clave_temporal


class MiddlewareSesion:
    """La cookie de sesión firmada (SessionMiddleware de Starlette).

    Se monta en la primera petición, cuando la configuración ya está cargada: así los tests y
    run.py pueden fijar la clave antes.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self._interior: SessionMiddleware | None = None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if self._interior is None:
            self._interior = SessionMiddleware(self.app, secret_key=clave_sesion(), session_cookie=COOKIE,
                                               max_age=DURACION_S, same_site="strict", https_only=False)
        await self._interior(scope, receive, send)


def huella(ajustes: Ajustes) -> str:
    """Resumen del hash de la contraseña: cambia si cambia la contraseña."""
    return hmac.new(clave_sesion().encode(), ajustes.admin_password_hash.encode(), hashlib.sha256).hexdigest()[:24]


def iniciar(request: Request) -> None:
    request.session.clear()
    request.session.update({"admin": True, "huella": huella(request.app.state.ajustes)})


def es_admin(conexion: HTTPConnection) -> bool:
    """¿Esta petición (o WebSocket) viene de alguien que ha entrado con la contraseña?"""
    ajustes: Ajustes = conexion.app.state.ajustes
    sesion = conexion.scope.get("session") or {}
    if not ajustes.admin_password_hash or not sesion.get("admin"):
        return False
    return hmac.compare_digest(str(sesion.get("huella", "")), huella(ajustes))


def mismo_origen(request: Request) -> bool:
    """La petición sale de una página de esta misma web (y no de otra que intenta colarla)."""
    origen = request.headers.get("origin") or request.headers.get("referer")
    if not origen:
        return True  # sin Origin (herramientas, tests): la cookie SameSite=Strict ya protege
    sitio = urlsplit(origen).netloc
    permitidos = {request.headers.get("host", ""), request.url.netloc}
    url_publica = request.app.state.ajustes.url_publica
    if url_publica:
        permitidos.add(urlsplit(url_publica).netloc)
    return sitio in permitidos


def exigir_admin(request: Request) -> None:
    """Dependencia de la API del admin: sin sesión, 401; si cambia algo, tiene que venir de esta web."""
    if not es_admin(request):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Tienes que entrar en /admin/entrar.")
    if request.method not in ("GET", "HEAD", "OPTIONS") and not mismo_origen(request):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Esta petición no sale del panel de HUECO.")


class FrenoIntentos:
    """Cuenta los fallos de contraseña por IP. Tras 5 seguidos, hay que esperar."""

    def __init__(self) -> None:
        self._ips: dict[str, tuple[int, float]] = {}  # ip → (fallos seguidos, esperar hasta)

    def espera_s(self, ip: str) -> int:
        """Segundos que faltan para poder volver a intentarlo (0 = ya puede)."""
        _, hasta = self._ips.get(ip, (0, 0.0))
        return max(0, math.ceil(hasta - time.monotonic()))

    def fallo(self, ip: str) -> None:
        fallos = self._ips.get(ip, (0, 0.0))[0] + 1
        hasta = 0.0
        if fallos >= MAX_FALLOS:
            hasta = time.monotonic() + min(ESPERA_MAX_S, ESPERA_BASE_S * 2 ** (fallos - MAX_FALLOS))
        if len(self._ips) > 1000:  # que nadie llene la memoria probando desde mil IPs
            self._ips.clear()
        self._ips[ip] = (fallos, hasta)

    def acierto(self, ip: str) -> None:
        self._ips.pop(ip, None)
