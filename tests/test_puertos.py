"""Qué puertos pueden ser la placa y cómo se explican los errores al abrirlos."""
from __future__ import annotations

import errno
from types import SimpleNamespace

import pytest
import serial

from app.arduino import puertos


def sistema(device: str, description: str = "n/a", vid: int | None = None) -> SimpleNamespace:
    """Un puerto tal y como lo describe pyserial."""
    return SimpleNamespace(device=device, description=description, vid=vid)


def test_candidatos_descarta_lo_que_no_es_usb_y_pone_primero_los_chips_de_arduino():
    lista = [
        sistema("/dev/cu.Bluetooth-Incoming-Port"),
        sistema("/dev/cu.debug-console"),
        sistema("COM1", "Puerto de comunicaciones"),          # puerto antiguo de la placa base
        sistema("COM7", "Dispositivo serie USB", vid=0x1234),  # USB, pero de un chip desconocido
        sistema("/dev/cu.wchusbserial1420"),                   # CH340 con el driver del fabricante
        sistema("/dev/cu.usbserial-110", "USB2.0-Serial", vid=0x1A86),
        sistema("/dev/cu.usbmodem1101", "IOUSBHostDevice", vid=0x2341),
    ]
    candidatos = puertos.candidatos(lista)
    assert [x.dispositivo for x in candidatos] == [
        "/dev/cu.usbmodem1101", "/dev/cu.usbserial-110", "/dev/cu.wchusbserial1420", "COM7"]
    chips = {x.dispositivo: x.chip for x in candidatos}
    assert chips["/dev/cu.usbserial-110"] == chips["/dev/cu.wchusbserial1420"] == "CH340 (clon de Arduino)"
    assert chips["/dev/cu.usbmodem1101"] == "Arduino" and chips["COM7"] is None
    # listar() enseña todos, marcando los que se ignoran
    assert sum(not x.candidato for x in puertos.listar(lista)) == 3


@pytest.mark.parametrize("error, motivo", [
    (serial.SerialException(errno.EBUSY, "could not open port /dev/cu.usbserial-110: [Errno 16] Resource busy"),
     "ocupado"),
    (serial.SerialException(errno.EAGAIN, "Could not exclusively lock port /dev/cu.usbserial-110"), "ocupado"),
    (serial.SerialException("could not open port 'COM3': PermissionError(13, 'Acceso denegado.', None, 5)"),
     "ocupado"),
    (serial.SerialException(errno.EACCES, "could not open port /dev/ttyUSB0: [Errno 13] Permission denied"),
     "permiso"),
    (serial.SerialException(errno.ENOENT, "could not open port /dev/cu.usbserial-9: [Errno 2] No such file"),
     "no_existe"),
    (serial.SerialException("could not open port 'COM9': FileNotFoundError(2, 'No se encuentra', None, 2)"),
     "no_existe"),
    (serial.SerialException("algo raro"), "error"),
])
def test_explica_los_errores_al_abrir(error, motivo):
    fallo = puertos.explicar(error)
    assert fallo.motivo == motivo
    assert fallo.aviso


def test_el_puerto_ocupado_dice_que_cerrar():
    assert "Monitor Serie" in puertos.explicar(serial.SerialException(errno.EBUSY, "busy")).aviso
