"""Contraseñas: hash con scrypt y verificación en tiempo constante.

Solo usa la biblioteca estándar, porque `run.py` lo usa antes de instalar las dependencias.
El hash se guarda en `.env` con el formato `scrypt:N:r:p:sal:hash` (base64 URL, sin «=»).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

N, R, P = 2**14, 8, 1  # coste de scrypt: ~16 MB de memoria y unos 50 ms por intento


def _b64(datos: bytes) -> str:
    return base64.urlsafe_b64encode(datos).decode().rstrip("=")


def _desb64(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def hash_password(password: str) -> str:
    sal = secrets.token_bytes(16)
    resumen = hashlib.scrypt(password.encode(), salt=sal, n=N, r=R, p=P, dklen=32)
    return f"scrypt:{N}:{R}:{P}:{_b64(sal)}:{_b64(resumen)}"


def verificar_password(password: str, guardado: str) -> bool:
    """True si la contraseña coincide con el hash guardado. Nunca lanza excepciones."""
    try:
        algoritmo, n, r, p, sal, esperado = guardado.split(":")
        if algoritmo != "scrypt":
            return False
        esperado_bytes = _desb64(esperado)
        calculado = hashlib.scrypt(password.encode(), salt=_desb64(sal), n=int(n), r=int(r), p=int(p),
                                   dklen=len(esperado_bytes))
        return hmac.compare_digest(calculado, esperado_bytes)
    except (ValueError, TypeError):
        return False
