#!/usr/bin/env python3
"""Arranca HUECO con un solo comando (en Windows, cambia «python3» por «py»).

    python3 run.py              prepara todo (la primera vez) y abre la web
    python3 run.py --lan        además, accesible desde los móviles de tu misma Wi-Fi
    python3 run.py test         pasa los tests (puedes añadir opciones de pytest)
    python3 run.py password     cambia la contraseña del admin
    python3 run.py placa        busca el Arduino y prueba el protocolo (con la web cerrada)

La primera vez crea el entorno virtual (.venv), instala las dependencias y genera el .env con
una clave secreta y el hash de la contraseña del admin (te la pide). Solo usa la biblioteca
estándar, para poder ejecutarse antes de que haya nada instalado.
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import venv
import webbrowser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
VENV = RAIZ / ".venv"
ENV = RAIZ / ".env"
ENV_EJEMPLO = RAIZ / ".env.example"
VERSION_MINIMA = (3, 11)  # lo que piden FastAPI y SQLModel


def avisar(texto: str) -> None:
    print(f"→ {texto}", flush=True)


def python_del_venv() -> Path:
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def comprobar_python() -> None:
    if sys.version_info < VERSION_MINIMA:
        sys.exit(f"✗ HUECO necesita Python {VERSION_MINIMA[0]}.{VERSION_MINIMA[1]} o superior y este es el "
                 f"{sys.version.split()[0]}. Descárgalo de https://www.python.org/downloads/")


# ---------- Entorno virtual y dependencias ----------
def preparar_entorno(requisitos: str = "requirements.txt") -> Path:
    """Crea .venv si no existe e instala las dependencias si han cambiado desde la última vez."""
    py = python_del_venv()
    if not py.exists():
        avisar("Creando el entorno virtual (.venv)…")
        venv.EnvBuilder(with_pip=True).create(VENV)
    archivos = sorted({"requirements.txt", requisitos})
    huella = hashlib.sha256(b"".join((RAIZ / f).read_bytes() for f in archivos)).hexdigest()
    marca = VENV / f".instalado-{requisitos}"
    if not marca.exists() or marca.read_text() != huella:
        avisar(f"Instalando dependencias ({requisitos}). La primera vez tarda un poco…")
        subprocess.check_call([str(py), "-m", "pip", "install", "--disable-pip-version-check", "-q",
                               "-r", requisitos], cwd=RAIZ)
        marca.write_text(huella)
    return py


# ---------- .env: clave secreta y contraseña del admin ----------
def leer_env() -> dict[str, str]:
    valores = {}
    if ENV.exists():
        for linea in ENV.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*([A-Z0-9_]+)\s*=\s*(.*)$", linea)
            if m:
                valores[m[1]] = m[2].strip().strip("'\"")
    return valores


def escribir_env(clave: str, valor: str) -> None:
    """Pone CLAVE=valor en .env, sustituyendo la línea si ya existe."""
    lineas = ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []
    for i, linea in enumerate(lineas):
        if re.match(rf"\s*{clave}\s*=", linea):
            lineas[i] = f"{clave}={valor}"
            break
    else:
        lineas.append(f"{clave}={valor}")
    ENV.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def asegurar_archivo_env() -> None:
    if not ENV.exists():
        avisar("Creando .env a partir de .env.example…")
        ENV.write_text(ENV_EJEMPLO.read_text(encoding="utf-8"), encoding="utf-8")


def pedir_password() -> str:
    if not sys.stdin.isatty():  # sin teclado (p. ej. lanzado desde un IDE): se genera una
        password = secrets.token_urlsafe(9)
        print(f"\n  Contraseña del admin generada: {password}\n"
              "  Apúntala. Para cambiarla: python3 run.py password\n")
        return password
    print("\nElige la contraseña del panel de administración (mínimo 8 caracteres).")
    while True:
        password = getpass.getpass("  Contraseña: ")
        if len(password) < 8:
            print("  ✗ Demasiado corta.")
        elif getpass.getpass("  Repítela: ") != password:
            print("  ✗ No coinciden.")
        else:
            return password


def cambiar_password() -> None:
    from app.seguridad import hash_password  # solo usa la biblioteca estándar

    asegurar_archivo_env()
    escribir_env("ADMIN_PASSWORD_HASH", hash_password(pedir_password()))
    avisar("Contraseña guardada en .env (solo su hash, nunca la contraseña).")


def preparar_env() -> None:
    asegurar_archivo_env()
    valores = leer_env()
    if not valores.get("SECRET_KEY"):
        escribir_env("SECRET_KEY", secrets.token_urlsafe(48))
    if not valores.get("ADMIN_PASSWORD_HASH"):
        cambiar_password()


# ---------- Servidor ----------
def puerto_libre(host: str, puerto: int) -> bool:
    with socket.socket() as s:
        try:
            s.bind((host, puerto))
            return True
        except OSError:
            return False


def ip_local() -> str | None:
    """IP de este ordenador en la red local (para abrir la web desde el móvil)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))  # no envía nada: solo elige la interfaz de red
            return s.getsockname()[0]
    except OSError:
        return None


def abrir_navegador_cuando_arranque(url: str) -> None:
    for _ in range(120):
        try:
            urllib.request.urlopen(url + "api/salud", timeout=1)
            webbrowser.open(url)
            return
        except Exception:
            time.sleep(0.5)


def arrancar(py: Path, lan: bool, puerto: int, abrir: bool, recargar: bool) -> int:
    host = "0.0.0.0" if lan else "127.0.0.1"
    if not puerto_libre(host, puerto):
        sys.exit(f"✗ El puerto {puerto} está ocupado. ¿Tienes HUECO abierto en otra ventana? "
                 f"Ciérralo o usa otro: python3 run.py --puerto {puerto + 1}")
    url = f"http://127.0.0.1:{puerto}/"
    entorno = dict(os.environ)
    print(f"\n  HUECO en marcha → {url}")
    if lan and (ip := ip_local()):
        print(f"  Desde el móvil (misma Wi-Fi) → http://{ip}:{puerto}/")
        entorno["URL_LAN"] = f"http://{ip}:{puerto}"  # para que el QR del mapa lleve esta dirección
    print("  Para pararlo: Ctrl+C\n", flush=True)
    if abrir:
        threading.Thread(target=abrir_navegador_cuando_arranque, args=(url,), daemon=True).start()
    orden = [str(py), "-m", "uvicorn", "app.main:app", "--host", host, "--port", str(puerto), "--no-access-log"]
    if recargar:
        orden.append("--reload")
    proceso = subprocess.Popen(orden, cwd=RAIZ, env=entorno)
    try:
        return proceso.wait()
    except KeyboardInterrupt:  # Ctrl+C: uvicorn también lo recibe y se apaga ordenadamente
        try:
            return proceso.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proceso.kill()
            return 1


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # consolas antiguas de Windows sin UTF-8
    parser = argparse.ArgumentParser(description="Arranca HUECO con un solo comando.")
    parser.add_argument("accion", nargs="?", default="web", choices=["web", "test", "password", "placa"],
                        help="web (por defecto), test, password o placa")
    parser.add_argument("--lan", action="store_true", help="accesible desde otros dispositivos de tu red")
    parser.add_argument("--puerto", type=int, default=8000, help="puerto de la web (por defecto 8000)")
    parser.add_argument("--no-abrir", action="store_true", help="no abrir el navegador al arrancar")
    parser.add_argument("--dev", action="store_true", help="recargar al cambiar el código")
    args, extra = parser.parse_known_args()

    comprobar_python()
    os.chdir(RAIZ)
    if args.accion == "password":
        cambiar_password()
        return 0
    if args.accion == "test":
        py = preparar_entorno("requirements-dev.txt")
        return subprocess.call([str(py), "-m", "pytest", *extra], cwd=RAIZ)
    if args.accion == "placa":  # lo que venga detrás (puerto, --vigilar) es para el diagnóstico
        py = preparar_entorno()
        return subprocess.call([str(py), "-m", "app.arduino.diagnostico", *extra], cwd=RAIZ)
    py = preparar_entorno()
    preparar_env()
    return arrancar(py, args.lan, args.puerto, not args.no_abrir, args.dev)


if __name__ == "__main__":
    sys.exit(main())
