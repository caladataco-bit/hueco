"""Canal: hablar con una placa ya abierta, de comando en comando.

Vale igual para el puerto de verdad (pyserial) que para la placa virtual: los dos tienen
write(), read() e in_waiting. Aquí se cumplen las reglas del protocolo:
  - Un comando cada vez: se manda un carácter y se espera SU respuesta antes del siguiente.
  - Antes de mandar, se vacía lo que haya llegado sin pedirlo (respuestas tardías, ruido).
  - Se lee línea a línea con un tiempo máximo. Las líneas vacías se ignoran; las mal formadas
    o las que no tocan se descartan y se anotan en el log. Las «ERR …» se registran como aviso.
"""
from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from . import protocolo as p

log = logging.getLogger("hueco.placa")

MAX_LINEA = 128  # una respuesta buena no pasa de 20 caracteres: más es ruido


class PuertoSerie(Protocol):
    """Lo que el canal necesita de un puerto (pyserial.Serial y PlacaVirtual lo cumplen)."""

    @property
    def in_waiting(self) -> int: ...
    def write(self, datos: bytes) -> int | None: ...
    def read(self, size: int = 1) -> bytes: ...
    def close(self) -> None: ...


@dataclass(frozen=True)
class Nota:
    """Una línea del log serie (lo que se verá en el panel del Arduino)."""

    tipo: str                # tx · rx · descartada · sin_respuesta · info · aviso · error
    texto: str
    detalle: str = ""
    sondeo: bool = False     # True si es del sondeo automático, no un comando manual
    ms: float | None = None  # lo que tardó la respuesta
    puerto: str = ""


@dataclass(frozen=True)
class Intercambio:
    """Un comando y lo que contestó la placa."""

    comando: str
    respuesta: p.Respuesta | None = None  # solo si es la respuesta que toca a ese comando
    linea: str | None = None              # el texto recibido, sin el salto de línea
    ms: float | None = None
    descartadas: tuple[str, ...] = ()     # líneas que llegaron pero no eran la respuesta

    @property
    def ok(self) -> bool:
        return self.respuesta is not None

    @property
    def descripcion(self) -> str:
        if not p.espera_respuesta(self.comando):
            return "sin respuesta: el sketch ignora este carácter"
        return p.describir(self.respuesta)

    def a_dict(self) -> dict[str, Any]:
        return {"comando": p.visible(self.comando), "linea": self.linea, "ok": self.ok,
                "descripcion": self.descripcion, "ms": None if self.ms is None else round(self.ms),
                "descartadas": list(self.descartadas)}


class Canal:
    def __init__(self, puerto: PuertoSerie, timeout_s: float = 0.5,
                 anotar: Callable[[Nota], None] | None = None, nombre: str = "") -> None:
        self.puerto = puerto
        self.timeout_s = timeout_s
        self.nombre = nombre
        self._anotar = anotar or (lambda nota: None)
        self._pendiente = bytearray()  # bytes recibidos que aún no forman una línea completa

    def preguntar(self, comando: str, timeout_s: float | None = None, sondeo: bool = False) -> Intercambio:
        """Manda un comando (un carácter, sin salto de línea) y espera su respuesta."""
        datos = p.codificar(comando)  # ValueError si no es un solo carácter ASCII
        self._vaciar(sondeo)
        self.puerto.write(datos)
        inicio = time.monotonic()
        self._nota("tx", p.visible(comando), sondeo=sondeo)
        if not p.espera_respuesta(comando):  # '\n' y '\r': el sketch no contesta
            return Intercambio(comando)

        limite = inicio + (self.timeout_s if timeout_s is None else timeout_s)
        descartadas: list[str] = []
        while (crudo := self._leer_linea(limite)) is not None:
            respuesta = p.parsear(crudo)
            if respuesta is None:  # línea vacía
                continue
            texto = p.decodificar(crudo)
            if isinstance(respuesta, p.ErrorPlaca):
                log.warning("La placa %s contestó «%s» al comando «%s»", self.nombre, texto, p.visible(comando))
            if p.responde_a(comando, respuesta):
                ms = (time.monotonic() - inicio) * 1000
                self._nota("rx", texto, p.describir(respuesta), sondeo, ms)
                return Intercambio(comando, respuesta, texto, ms, tuple(descartadas))
            descartadas.append(texto)
            motivo = respuesta.motivo if isinstance(respuesta, p.LineaRara) else "no es la respuesta a este comando"
            self._nota("descartada", texto, motivo, sondeo)
        self._nota("sin_respuesta", p.visible(comando),
                   f"sin respuesta en {limite - inicio:.1f} s", sondeo)
        return Intercambio(comando, descartadas=tuple(descartadas))

    def saludar(self, intentos: int = 2, timeout_s: float = 1.0, pausa_s: float = 1.2,
                esperar: Callable[[float], Any] = time.sleep) -> Intercambio:
        """Manda '0' hasta que la placa conteste algo con sentido (o se acaben los intentos).

        Entre intento e intento se deja `pausa_s` de silencio: si el Uno aún está en su gestor de
        arranque, cada carácter que recibe alarga la espera, y sin pausa podría no arrancar nunca.
        `esperar(segundos)` devuelve True si hay que abandonar (p. ej. porque la web se cierra).
        """
        intercambio = Intercambio(p.SALUDO)
        for intento in range(intentos):
            intercambio = self.preguntar(p.SALUDO, timeout_s)
            # Contestó el saludo, o contestó otra cosa válida (otra placa): no hace falta insistir
            if intercambio.ok or any(not isinstance(p.parsear(t), p.LineaRara) for t in intercambio.descartadas):
                return intercambio
            if intento < intentos - 1 and esperar(pausa_s):
                break
        return intercambio

    def cerrar(self) -> None:
        try:
            self.puerto.close()
        except Exception:  # p. ej. la placa ya se había desenchufado
            pass

    # ---------- Lectura ----------
    def _vaciar(self, sondeo: bool) -> None:
        """Tira lo que haya llegado sin pedirlo (anotándolo), para no confundirlo con la respuesta."""
        esperando = self.puerto.in_waiting
        if esperando:
            self._pendiente += self.puerto.read(esperando)
        if not self._pendiente:
            return
        for crudo in bytes(self._pendiente).split(b"\n"):
            if texto := p.decodificar(crudo):
                self._nota("descartada", texto, "llegó sin pedirla", sondeo)
        self._pendiente.clear()

    def _leer_linea(self, limite: float) -> bytes | None:
        """Devuelve la siguiente línea completa (sin el «\\n») o None si se acaba el tiempo."""
        while True:
            fin = self._pendiente.find(b"\n")
            if fin >= 0:
                linea = bytes(self._pendiente[:fin])
                del self._pendiente[:fin + 1]
                return linea
            if len(self._pendiente) > MAX_LINEA:  # ruido sin saltos de línea: se suelta como línea rara
                linea = bytes(self._pendiente)
                self._pendiente.clear()
                return linea
            if time.monotonic() >= limite:
                return None
            self._pendiente += self.puerto.read(max(1, self.puerto.in_waiting))

    def _nota(self, tipo: str, texto: str, detalle: str = "", sondeo: bool = False,
              ms: float | None = None) -> None:
        self._anotar(Nota(tipo, texto, detalle, sondeo, ms, self.nombre))
