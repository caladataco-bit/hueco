"""Puertos serie: cuáles pueden ser la placa y cómo abrirlos.

Aquí está lo que cambia de un sistema operativo a otro, para que el resto no tenga que saberlo:
  - Mac:     /dev/cu.usbserial-XXXX o /dev/cu.wchusbserialXXXX (clones con chip CH340) y
             /dev/cu.usbmodemXXXX (Arduino oficial). Se usan los «cu.», nunca los «tty.».
  - Windows: COM3, COM4… (Administrador de dispositivos → Puertos (COM y LPT)).
  - Linux:   /dev/ttyUSB0 (CH340) o /dev/ttyACM0 (oficial).
Los puertos Bluetooth y las consolas internas del Mac se descartan: no son USB.
"""
from __future__ import annotations

import errno
import os
import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from typing import Any

import serial
from serial.tools import list_ports

LECTURA_S = 0.05  # lo máximo que espera cada read(): así las esperas largas se pueden cortar a tiempo

# Chips USB-serie de las placas Arduino y de sus clones (identificador USB del fabricante, «VID»)
CHIPS = {
    0x2341: "Arduino",
    0x2A03: "Arduino",
    0x1A86: "CH340 (clon de Arduino)",
    0x0403: "FTDI",
    0x10C4: "CP210x",
    0x067B: "PL2303",
}
_PARECE_USB = re.compile(r"usbserial|usbmodem|wchusbserial|SLAB_USBtoUART|ttyUSB|ttyACM", re.I)
_NUNCA = re.compile(r"bluetooth|debug-console", re.I)

AVISO_OCUPADO = ("El puerto está ocupado por otro programa. Cierra el Monitor Serie (o el Serial "
                 "Plotter) del IDE de Arduino, o la otra ventana de HUECO si tienes dos abiertas.")


@dataclass(frozen=True)
class Puerto:
    dispositivo: str           # lo que se abre: /dev/cu.usbserial-110, COM3…
    descripcion: str           # lo que dice el sistema, p. ej. «USB2.0-Serial»
    chip: str | None = None    # chip reconocido (CH340, Arduino…), si lo es
    candidato: bool = True     # False si no puede ser la placa (Bluetooth, consola interna…)

    def a_dict(self) -> dict[str, Any]:
        return asdict(self)


def _desde_sistema(info: Any) -> Puerto:
    dispositivo = info.device
    descripcion = info.description if info.description and info.description != "n/a" else "puerto serie"
    chip = CHIPS.get(info.vid)
    if chip is None and "wchusbserial" in dispositivo.lower():
        chip = CHIPS[0x1A86]
    usb = info.vid is not None or bool(_PARECE_USB.search(dispositivo))
    return Puerto(dispositivo, descripcion, chip, usb and not _NUNCA.search(dispositivo))


def listar(infos: Iterable[Any] | None = None) -> list[Puerto]:
    """Todos los puertos serie del ordenador, también los que no pueden ser la placa."""
    return [_desde_sistema(i) for i in (list_ports.comports() if infos is None else infos)]


def candidatos(infos: Iterable[Any] | None = None) -> list[Puerto]:
    """Puertos que pueden ser la placa (USB). Primero los de chips típicos de Arduino."""
    return sorted((x for x in listar(infos) if x.candidato), key=lambda x: (x.chip is None, x.dispositivo))


def abrir(dispositivo: str, baudios: int) -> serial.Serial:
    """Abre el puerto en exclusiva. Ojo: al abrirlo, el Uno se reinicia y tarda ~2 s en contestar."""
    puerto = serial.Serial(dispositivo, baudios, timeout=LECTURA_S, write_timeout=1.0, exclusive=True)
    _exclusivo_del_todo(puerto)
    return puerto


def _exclusivo_del_todo(puerto: serial.Serial) -> None:
    """Mac y Linux: nadie más puede abrir el puerto mientras lo usamos (p. ej. el Monitor Serie).

    El `exclusive=True` de pyserial solo frena a otros programas que también lo pidan; esto
    frena a todos. En Windows no hace falta: los puertos COM ya son exclusivos.
    """
    if os.name != "posix":
        return
    try:
        import fcntl
        import termios

        fcntl.ioctl(puerto.fileno(), termios.TIOCEXCL)
    except (ImportError, AttributeError, OSError):
        pass  # no es imprescindible


@dataclass(frozen=True)
class FalloPuerto:
    motivo: str  # ocupado · permiso · no_existe · error
    aviso: str   # qué hacer, explicado para una persona


def explicar(error: BaseException) -> FalloPuerto:
    """Traduce el error al abrir un puerto en algo que se pueda arreglar."""
    numero = getattr(error, "errno", None)
    texto = str(error)
    # Windows dice «PermissionError» cuando otro programa tiene el puerto abierto
    if (numero in (errno.EBUSY, errno.EAGAIN) or "PermissionError(" in texto
            or "busy" in texto.lower() or "exclusively lock" in texto):
        return FalloPuerto("ocupado", AVISO_OCUPADO)
    if numero == errno.EACCES:
        return FalloPuerto("permiso", "No hay permiso para abrir el puerto. En Linux: "
                                      "sudo usermod -aG dialout $USER y vuelve a iniciar sesión.")
    if numero == errno.ENOENT or "FileNotFoundError(" in texto:
        return FalloPuerto("no_existe", "Ese puerto no existe. ¿Está enchufada la placa? Comprueba el "
                                        "nombre en el IDE de Arduino (Herramientas → Puerto).")
    return FalloPuerto("error", f"No se pudo abrir el puerto ({texto}).")
