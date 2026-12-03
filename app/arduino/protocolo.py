"""Protocolo serie de HUECO: el «idioma» que habla el sketch (arduino/hueco/hueco.ino).

Módulo PURO: no abre puertos ni espera nada, solo traduce entre texto y datos. Por eso se puede
probar sin placa (tests/test_protocolo.py).

    envío    respuesta
    '0'  →   ACK;BOARD=HUECO   saludo (handshake): así se sabe que es una placa HUECO
    '1'  →   DIST_CM:<cm>      distancia medida, entero (0 = sin eco)
    '2'  →   OCUPADA:<0|1>     1 = hay coche. Lo decide el Arduino, la web no lo recalcula
    otro →   ERR Unknown       ('\\n' y '\\r' no tienen respuesta: el sketch los ignora)

9600 baudios. Comandos de un solo carácter, sin salto de línea. La placa no envía nada por su
cuenta: solo contesta, cada respuesta en una línea terminada en «\\r\\n».
"""
from __future__ import annotations

import re
from dataclasses import dataclass

BAUDIOS = 9600
NOMBRE_PLACA = "HUECO"
SALUDO, DISTANCIA, OCUPACION = "0", "1", "2"
SIN_RESPUESTA = ("\n", "\r")   # el sketch no contesta a estos dos
DISTANCIA_MAXIMA_CM = 600      # el HC-SR04 con timeout de 30 ms no pasa de ~515 cm


@dataclass(frozen=True)
class Ack:
    """Respuesta al saludo. `placa` es el nombre que dice la placa (HUECO si es la nuestra)."""
    placa: str

    @property
    def es_hueco(self) -> bool:
        return self.placa == NOMBRE_PLACA


@dataclass(frozen=True)
class Distancia:
    cm: int  # 0 = sin eco

    @property
    def sin_eco(self) -> bool:
        return self.cm == 0


@dataclass(frozen=True)
class Ocupacion:
    ocupada: bool


@dataclass(frozen=True)
class ErrorPlaca:
    """La placa no ha entendido el comando (p. ej. «ERR Unknown»)."""
    texto: str


@dataclass(frozen=True)
class LineaRara:
    """Línea mal formada o desconocida: se anota en el log y se ignora."""
    texto: str
    motivo: str


Respuesta = Ack | Distancia | Ocupacion | ErrorPlaca | LineaRara

_ACK = re.compile(r"ACK;BOARD=(\S+)")
_DISTANCIA = re.compile(r"DIST_CM:(-?\d+)")
_OCUPACION = re.compile(r"OCUPADA:(-?\d+)")
_ESPERADA = {SALUDO: Ack, DISTANCIA: Distancia, OCUPACION: Ocupacion}


def decodificar(crudo: bytes | str) -> str:
    """Bytes del puerto → texto sin espacios ni saltos de línea alrededor (los bytes raros se cambian por �)."""
    if isinstance(crudo, bytes):
        crudo = crudo.decode("ascii", errors="replace")
    return crudo.strip()


def parsear(crudo: bytes | str) -> Respuesta | None:
    """Traduce una línea de la placa. Devuelve None si está vacía (se ignora sin más)."""
    texto = decodificar(crudo)
    if not texto:
        return None
    if m := _ACK.fullmatch(texto):
        return Ack(m[1])
    if m := _DISTANCIA.fullmatch(texto):
        cm = int(m[1])
        if 0 <= cm <= DISTANCIA_MAXIMA_CM:
            return Distancia(cm)
        return LineaRara(texto, "distancia fuera de rango")
    if m := _OCUPACION.fullmatch(texto):
        if m[1] in ("0", "1"):
            return Ocupacion(m[1] == "1")
        return LineaRara(texto, "OCUPADA solo puede ser 0 o 1")
    if texto.startswith("ERR"):
        return ErrorPlaca(texto)
    return LineaRara(texto, "formato desconocido")


def comando_valido(comando: str) -> bool:
    """Un solo carácter ASCII (el sketch lee los comandos de byte en byte)."""
    return len(comando) == 1 and comando.isascii()


def codificar(comando: str) -> bytes:
    """El byte que se envía: el carácter tal cual, SIN salto de línea."""
    if not comando_valido(comando):
        raise ValueError("Los comandos son de un solo carácter ASCII")
    return comando.encode("ascii")


def espera_respuesta(comando: str) -> bool:
    return comando not in SIN_RESPUESTA


def visible(comando: str) -> str:
    """El comando tal y como se enseña en el log («\\n» en vez de un salto de línea de verdad)."""
    return {"\n": "\\n", "\r": "\\r", " ": "espacio"}.get(comando, comando)


def responde_a(comando: str, respuesta: Respuesta | None) -> bool:
    """¿Es esta la respuesta que toca a ese comando? Sirve para descartar respuestas que llegan tarde.

    '0' → Ack, '1' → Distancia, '2' → Ocupacion; cualquier otro carácter → ErrorPlaca.
    """
    return isinstance(respuesta, _ESPERADA.get(comando, ErrorPlaca))


def describir(respuesta: Respuesta | None) -> str:
    """Explicación en castellano para el log del admin."""
    match respuesta:
        case None:
            return "sin respuesta"
        case Ack() if respuesta.es_hueco:
            return "saludo OK: es una placa HUECO"
        case Ack():
            return f"saludo de otra placa ({respuesta.placa}): no es HUECO"
        case Distancia() if respuesta.sin_eco:
            return "distancia: sin eco (0)"
        case Distancia():
            return f"distancia: {respuesta.cm} cm"
        case Ocupacion():
            return "ocupada: sí (hay coche)" if respuesta.ocupada else "ocupada: no (libre)"
        case ErrorPlaca():
            return f"{respuesta.texto}: la placa no reconoce el comando"
        case LineaRara():
            return f"descartada ({respuesta.motivo})"
    return str(respuesta)
