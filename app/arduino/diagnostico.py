"""Diagnóstico de la placa: lista los puertos serie y prueba el saludo en cada uno.

    python3 run.py placa              busca la placa HUECO y hace una lectura
    python3 run.py placa COM3         prueba solo ese puerto (en Mac, p. ej. /dev/cu.usbserial-110)
    python3 run.py placa --vigilar    además, enseña las lecturas en directo (Ctrl+C para salir)

Antes, cierra la web y el Monitor Serie del IDE de Arduino: solo un programa puede usar el
puerto a la vez.
"""
from __future__ import annotations

import argparse
import sys
import time

import serial

from ..config import obtener_ajustes
from . import protocolo as p
from . import puertos
from .canal import Canal, Intercambio


def _mostrar(intercambio: Intercambio) -> None:
    for linea in intercambio.descartadas:
        print(f"      (descartada: {linea!r})")
    comando = p.visible(intercambio.comando)
    if intercambio.ok:
        print(f"    → {comando}   ← {intercambio.linea:<17} {intercambio.descripcion} · {intercambio.ms:.0f} ms")
    else:
        print(f"    → {comando}   ✗ {intercambio.descripcion}")


def _probar(puerto: puertos.Puerto, baudios: int, espera_s: float, timeout_s: float) -> Canal | None:
    print(f"Probando {puerto.dispositivo} a {baudios} baudios…")
    try:
        abierto = puertos.abrir(puerto.dispositivo, baudios)
    except (serial.SerialException, OSError, ValueError) as error:
        print(f"  ✗ {puertos.explicar(error).aviso}\n")
        return None
    canal = Canal(abierto, timeout_s, nombre=puerto.dispositivo)
    print(f"  · Abierto. Esperando {espera_s:g} s a que la placa se reinicie…")
    time.sleep(espera_s)
    saludo = canal.saludar(intentos=2, timeout_s=max(1.0, timeout_s))
    _mostrar(saludo)
    if isinstance(saludo.respuesta, p.Ack) and saludo.respuesta.es_hueco:
        return canal
    canal.cerrar()
    if isinstance(saludo.respuesta, p.Ack):
        print("  ✗ Es otra placa, no HUECO.\n")
    else:
        print("  ✗ No contesta al saludo. ¿Tiene cargado el sketch hueco.ino?\n")
    return None


def _vigilar(canal: Canal) -> None:
    print("\nLecturas en directo (Ctrl+C para salir). Pon la mano encima del sensor:")
    try:
        while True:
            ocupacion = canal.preguntar(p.OCUPACION).respuesta
            distancia = canal.preguntar(p.DISTANCIA).respuesta
            estado = "sin respuesta"
            if isinstance(ocupacion, p.Ocupacion):
                estado = "OCUPADA (LED rojo)" if ocupacion.ocupada else "libre (LED verde)"
            medida = p.describir(distancia) if isinstance(distancia, p.Distancia) else "distancia: ?"
            print(f"  {time.strftime('%H:%M:%S')}  {estado:<19} {medida}")
            time.sleep(0.5)
    except KeyboardInterrupt:
        print()


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # consolas antiguas de Windows
    parser = argparse.ArgumentParser(prog="python3 run.py placa",
                                     description="Busca la placa HUECO y prueba el protocolo serie.")
    parser.add_argument("puerto", nargs="?", help="puerto a probar (por defecto, todos los USB)")
    parser.add_argument("--vigilar", action="store_true", help="enseña las lecturas en directo hasta Ctrl+C")
    args = parser.parse_args(argv)
    ajustes = obtener_ajustes()

    print("HUECO · diagnóstico de la placa\n\nPuertos serie de este ordenador:")
    todos = puertos.listar()
    for x in todos:
        chip = f" · {x.chip}" if x.chip else ""
        nota = "" if x.candidato else "   (no es USB: se ignora)"
        print(f"  {x.dispositivo}   ({x.descripcion}{chip}){nota}")
    if not todos:
        print("  (ninguno)")
    print()

    elegido = args.puerto or ajustes.serial_puerto
    if elegido:
        a_probar = [next((x for x in todos if x.dispositivo == elegido), puertos.Puerto(elegido, "indicado a mano"))]
    else:
        a_probar = puertos.candidatos()
    if not a_probar:
        print("✗ No hay ningún puerto USB-serie. ¿Está enchufada la placa? ¿El cable es de datos y no solo\n"
              "  de carga? En Windows, si no aparece ningún COM nuevo al enchufarla, falta el driver del chip CH340.")
        return 1

    for puerto in a_probar:
        canal = _probar(puerto, ajustes.serial_baudios, ajustes.serial_espera_reset_s, ajustes.serial_timeout_s)
        if canal is None:
            continue
        try:
            print("  ✓ Es una placa HUECO. Una lectura:")
            for comando in (p.OCUPACION, p.DISTANCIA):
                _mostrar(canal.preguntar(comando))
            print(f"\n✓ Todo bien: la web la encontrará sola en {puerto.dispositivo}.")
            if args.vigilar:
                _vigilar(canal)
        except (serial.SerialException, OSError):
            print("\n✗ Se ha perdido la placa: ¿se ha desenchufado?")
            return 1
        finally:
            canal.cerrar()
        return 0

    print("✗ Ningún puerto es una placa HUECO. Comprueba que el sketch hueco.ino está cargado y que el\n"
          "  Monitor Serie del IDE de Arduino está cerrado.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
