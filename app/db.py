"""Base de datos SQLite (SQLModel)."""
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import event
from sqlalchemy.engine import URL, Engine
from sqlmodel import Session, SQLModel, create_engine

from .config import obtener_ajustes

_motor: Engine | None = None


def motor() -> Engine:
    global _motor
    if _motor is None:
        ajustes = obtener_ajustes()
        ruta = ajustes.ruta(ajustes.db_ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        # check_same_thread=False: el hilo del Arduino y el servidor comparten el motor
        _motor = create_engine(URL.create("sqlite", database=str(ruta)),
                               connect_args={"check_same_thread": False})
        event.listen(_motor, "connect", _configurar_conexion)
    return _motor


def _configurar_conexion(conexion, _registro) -> None:
    cursor = conexion.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")   # se puede leer mientras se escribe
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


def crear_tablas() -> None:
    from . import models  # noqa: F401  (al importarlo se registran las tablas)

    SQLModel.metadata.create_all(motor())


def sesion() -> Session:
    return Session(motor(), expire_on_commit=False)


def sesion_dependencia() -> Iterator[Session]:
    """Para pedir una sesión en las rutas de FastAPI con Depends()."""
    with sesion() as s:
        yield s


def cerrar() -> None:
    """Cierra las conexiones (al apagar y en los tests)."""
    global _motor
    if _motor is not None:
        _motor.dispose()
        _motor = None
