"""Placa virtual: imita el sketch hueco.ino cuando no hay Arduino enchufado.

Se comporta como un puerto serie (write, read, in_waiting), así que la web habla con ella
exactamente igual que con la placa de verdad: mismo protocolo y mismo código. Todo lo que sale
de aquí se etiqueta como «VIRTUAL»: son datos simulados.

Igual que el sketch:
  - lee UN carácter por vuelta de loop() y contesta en esa misma vuelta,
  - lectura válida si 0 < d < 300; ocupada si d < umbral (40 cm),
  - sin eco (0) o fuera de rango: sigue ocupada solo si la última lectura válida era < 15 cm.
"""
from __future__ import annotations

import random
import time
from collections import deque

from . import protocolo as p

VUELTA_S = (0.02, 0.15)  # lo que tarda en contestar: hasta una vuelta de loop() (~110-150 ms)
FUERA_DE_RANGO_CM = 300
PEGADO_CM = 15


def decidir_como_el_sketch(distancia: int, ultima_valida: int, umbral_cm: int) -> tuple[bool, int]:
    """La misma lógica que loop() del sketch. Devuelve (ocupada, nueva última lectura válida)."""
    valida = 0 < distancia < FUERA_DE_RANGO_CM
    if valida:
        ultima_valida = distancia
    ocupada = distancia < umbral_cm if valida else ultima_valida < PEGADO_CM
    return ocupada, ultima_valida


class PatronAutomatico:
    """Coches que llegan y se van solos, para que la plaza virtual cambie durante la demo."""

    LIBRE_S = (20.0, 50.0)
    OCUPADA_S = (25.0, 70.0)

    def __init__(self, rng: random.Random) -> None:
        self._rng = rng
        self.ocupada = rng.random() < 0.5
        self._hasta = time.monotonic() + rng.uniform(8.0, 20.0)  # el primer cambio llega pronto

    def distancia(self, t: float) -> int:
        while t >= self._hasta:
            self.ocupada = not self.ocupada
            self._hasta += self._rng.uniform(*(self.OCUPADA_S if self.ocupada else self.LIBRE_S))
        if self.ocupada:
            return self._rng.randint(16, 27)  # los bajos de un coche
        # Nada encima: el techo (o, a veces, ningún eco)
        return 0 if self._rng.random() < 0.08 else self._rng.randint(185, 245)


class PlacaVirtual:
    def __init__(self, umbral_cm: int = 40, semilla: int | None = None,
                 vuelta_s: tuple[float, float] = VUELTA_S) -> None:
        self.timeout = 0.05                      # como el puerto real: lo que espera cada read()
        self.umbral_cm = umbral_cm
        self.distancia_fija: int | None = None   # None = coches que van y vienen solos
        self.ocupada = False                     # lo que marcarían los LED ahora mismo
        self._rng = random.Random(semilla)
        self._vuelta = vuelta_s
        self._patron = PatronAutomatico(self._rng)
        self._ultima_valida = 999                # como «static int ultima = 999» del sketch
        self._en_camino: deque[tuple[float, bytes]] = deque()  # (cuándo llega, bytes)
        self._listo = bytearray()                # bytes ya llegados, listos para leer
        self._libre_en = 0.0                     # cuándo acaba la última vuelta comprometida

    # ---------- Controles (desde el admin) ----------
    def fijar_distancia(self, cm: int | None) -> None:
        """Distancia que «mide» la placa. None vuelve al modo automático."""
        if cm is not None and not 0 <= cm <= p.DISTANCIA_MAXIMA_CM:
            raise ValueError(f"La distancia tiene que estar entre 0 y {p.DISTANCIA_MAXIMA_CM} cm")
        self.distancia_fija = cm

    def reiniciar(self) -> None:
        """Como al pulsar el botón de reset: se pierde lo que estuviera a medias."""
        self._en_camino.clear()
        self._listo.clear()
        self._libre_en = 0.0

    # ---------- Lo que hace de puerto serie ----------
    @property
    def in_waiting(self) -> int:
        self._recoger()
        return len(self._listo)

    def write(self, datos: bytes) -> int:
        t = max(time.monotonic(), self._libre_en)
        for byte in datos:
            # Cada carácter se lee en una vuelta de loop(): uno detrás de otro, nunca a la vez
            t += self._rng.uniform(*self._vuelta)
            if respuesta := self._vuelta_de_loop(chr(byte), t):
                self._en_camino.append((t, respuesta))
        self._libre_en = t
        return len(datos)

    def read(self, size: int = 1) -> bytes:
        limite = time.monotonic() + (self.timeout or 0.0)
        while True:
            self._recoger()
            if self._listo or time.monotonic() >= limite:
                datos = bytes(self._listo[:size])
                del self._listo[:size]
                return datos
            siguiente = self._en_camino[0][0] if self._en_camino else limite
            time.sleep(max(0.0, min(siguiente, limite) - time.monotonic()) + 0.0005)

    def close(self) -> None:
        self.reiniciar()

    # ---------- Lo que hace de Arduino ----------
    def _medir(self, t: float) -> int:
        return self._patron.distancia(t) if self.distancia_fija is None else self.distancia_fija

    def _vuelta_de_loop(self, caracter: str, t: float) -> bytes:
        """Una vuelta de loop(): medir, decidir como el sketch y contestar al carácter."""
        distancia = self._medir(t)
        self.ocupada, self._ultima_valida = decidir_como_el_sketch(distancia, self._ultima_valida, self.umbral_cm)
        if caracter == p.SALUDO:
            texto = "ACK;BOARD=HUECO"
        elif caracter == p.DISTANCIA:
            texto = f"DIST_CM:{distancia}"
        elif caracter == p.OCUPACION:
            texto = f"OCUPADA:{int(self.ocupada)}"
        elif caracter in p.SIN_RESPUESTA:
            return b""
        else:
            texto = "ERR Unknown"
        return (texto + "\r\n").encode("ascii")  # Serial.println acaba en \r\n

    def _recoger(self) -> None:
        ahora = time.monotonic()
        while self._en_camino and self._en_camino[0][0] <= ahora:
            self._listo += self._en_camino.popleft()[1]
