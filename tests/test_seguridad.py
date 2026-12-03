"""Hash de la contraseña del admin."""
from __future__ import annotations

from app.seguridad import hash_password, verificar_password


def test_hash_y_verificacion():
    guardado = hash_password("hueco-2026")
    assert guardado.startswith("scrypt:")
    assert "hueco-2026" not in guardado
    assert verificar_password("hueco-2026", guardado)
    assert not verificar_password("otra-cosa", guardado)
    assert hash_password("hueco-2026") != guardado  # sal distinta cada vez


def test_hash_mal_formado_no_rompe():
    for malo in ("", "nada", "bcrypt:1:2:3:4:5", "scrypt:x:8:1:a:b", "scrypt:16384:8:1:a:b"):
        assert verificar_password("x", malo) is False
