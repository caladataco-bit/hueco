"""El mapa público «Encuentra hueco»: página, idiomas, QR, plano de calles y marca."""
from __future__ import annotations

import json
import re
from types import SimpleNamespace

import pytest
from starlette.requests import Request

from app.i18n import COOKIE, TEXTOS, idioma
from app.rutas.publico import enlace_publico


def config_de(html: str) -> dict:
    """La configuración que la página pasa a mapa.js."""
    bloque = re.search(r'<script type="application/json" id="config-mapa">(.*?)</script>', html, re.S)
    assert bloque, "falta la configuración del mapa"
    return json.loads(bloque.group(1))


def peticion(url: str, cabeceras: dict[str, str] | None = None, **ajustes) -> Request:
    """Una petición de Starlette sin servidor, con los ajustes que lee `enlace_publico`."""
    from urllib.parse import urlsplit

    partes = urlsplit(url)
    app = SimpleNamespace(state=SimpleNamespace(ajustes=SimpleNamespace(**{"url_publica": "", "url_lan": "", **ajustes})))
    alcance = {
        "type": "http", "method": "GET", "scheme": partes.scheme, "path": partes.path,
        "query_string": partes.query.encode(), "root_path": "", "app": app,
        "server": (partes.hostname, partes.port or 80),
        "headers": [(k.lower().encode(), v.encode()) for k, v in {"host": partes.netloc, **(cabeceras or {})}.items()],
    }
    return Request(alcance)


def test_mapa_en_espanol_por_defecto(cliente):
    r = cliente.get("/mapa")
    assert r.status_code == 200
    html = r.text
    assert '<html lang="es">' in html
    assert "Encuentra hueco" in html and "Llévame a la más cercana" in html
    config = config_de(html)
    assert config["lang"] == "es" and config["sensor_fisico"] == "HUE-000"
    assert config["umbral_cm"] == 40  # sale de la configuración, no está escrito en la web
    assert config["t"] == TEXTOS["es"]["js"]
    assert config["inicial"]["total"] == 48
    # Sin Arduino, la plaza física nunca se presenta como «en directo»
    assert config["placa"]["en_directo"] is False
    assert "todas las plazas son simuladas" in html
    assert COOKIE not in r.headers.get("set-cookie", "")


def test_mapa_en_ingles_y_se_recuerda(cliente):
    r = cliente.get("/mapa?lang=en")
    assert '<html lang="en">' in r.text and "Find a spot" in r.text
    assert config_de(r.text)["t"] == TEXTOS["en"]["js"]
    assert f"{COOKIE}=en" in r.headers["set-cookie"]
    # La cookie manda en la siguiente visita sin ?lang
    assert '<html lang="en">' in cliente.get("/mapa").text


def test_mapa_usa_el_idioma_del_navegador(cliente):
    r = cliente.get("/mapa", headers={"accept-language": "en-GB,en;q=0.9"})
    assert '<html lang="en">' in r.text


@pytest.mark.parametrize("cabeceras, query, esperado", [
    ({}, "", "es"),
    ({"accept-language": "fr-FR,en;q=0.8"}, "", "en"),
    ({"accept-language": "en-US"}, "lang=es", "es"),
    ({"cookie": f"{COOKIE}=en"}, "", "en"),
    ({"cookie": f"{COOKIE}=en"}, "lang=es", "es"),
    ({"cookie": f"{COOKIE}=xx"}, "lang=de", "es"),
])
def test_idioma_elegido(cabeceras, query, esperado):
    assert idioma(peticion(f"http://localhost:8000/mapa?{query}", cabeceras)) == esperado


def forma(valor):
    """La estructura de unos textos sin el texto en sí: claves, listas, huecos {x} y marcas [PENDIENTE: …]."""
    if isinstance(valor, dict):
        return {clave: forma(v) for clave, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [forma(v) for v in valor]
    if isinstance(valor, str):
        return sorted(re.findall(r"\{(\w+)\}", valor)), len(re.findall(r"\[(?:PENDIENTE|FOTO): ", valor))
    return type(valor).__name__


def test_textos_completos_en_los_dos_idiomas():
    # Mismas claves en todos los niveles, listas igual de largas, los mismos huecos ({umbral}, {nombre}…)
    # y las mismas marcas de lo que falta: así ninguna frase se queda a medias en inglés para el pitch
    assert forma(TEXTOS["es"]) == forma(TEXTOS["en"])


def test_enlace_publico_por_orden_de_preferencia():
    # 1) la URL pública del .env (p. ej. el túnel del día de la presentación)
    assert enlace_publico(peticion("http://127.0.0.1:8000/mapa", url_publica="https://hueco.example/"), "/mapa") \
        == ("https://hueco.example/mapa", False)
    # 2) la dirección por la que ha llegado la visita, si no es local
    assert enlace_publico(peticion("http://192.168.1.20:8000/mapa"), "/mapa") == ("http://192.168.1.20:8000/mapa", False)
    # 3) la de la Wi-Fi que pone run.py --lan
    assert enlace_publico(peticion("http://localhost:8000/mapa", url_lan="http://192.168.1.20:8000"), "/mapa") \
        == ("http://192.168.1.20:8000/mapa", False)
    # 4) la local, avisando de que solo sirve en este ordenador
    assert enlace_publico(peticion("http://localhost:8000/mapa"), "/mapa") == ("http://localhost:8000/mapa", True)


def test_qr_del_mapa(cliente):
    r = cliente.get("/qr/mapa.svg")
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/svg+xml")
    assert r.text.lstrip().startswith("<svg") and "#0f1b2d" in r.text.lower()
    assert "/mapa" in r.text  # la URL va en el título del SVG
    assert r.headers["cache-control"] == "no-store"
    # Abierta en localhost, la página avisa de que ese enlace no sirve para los móviles
    assert "solo funciona en este ordenador" in cliente.get("http://localhost/mapa").text
    assert "solo funciona en este ordenador" not in cliente.get("http://192.168.1.20/mapa").text


def test_plano_de_calles(cliente):
    r = cliente.get("/api/calles")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/geo+json")
    datos = r.json()
    assert datos["type"] == "FeatureCollection" and len(datos["features"]) > 50
    calles = {f["properties"]["nombre"] for f in datos["features"]}
    assert "Carrer de Cadis" in calles  # la calle de la plaza física
    assert all(f["geometry"]["type"] == "LineString" for f in datos["features"])


def test_marca_y_favicon(cliente):
    favicon = cliente.get("/favicon.ico")
    assert favicon.status_code == 200 and favicon.content.startswith(b"\x89PNG")
    for archivo in ("favicon.svg", "icono_hueco.svg", "icono_hueco_oscuro.svg", "logo_hueco_claro.svg",
                    "logo_hueco_oscuro.svg", "marca_hueco_oscuro.svg"):
        r = cliente.get(f"/marca/{archivo}")
        assert r.status_code == 200 and "<svg" in r.text, archivo
    assert cliente.get("/marca/apple-touch-icon.png").content.startswith(b"\x89PNG")


def test_recursos_sin_cdn(cliente):
    """El día de la presentación no hace falta Internet: todo se sirve desde la propia web."""
    html = cliente.get("/mapa").text
    externos = [u for u in re.findall(r'(?:src|href)="([^"]+)"', html) if u.startswith("http")]
    assert externos == [], externos
    for ruta in ("/static/vendor/leaflet/leaflet.js", "/static/vendor/alpine/alpine.min.js",
                 "/static/js/mapa.js", "/static/js/tiempo-real.js", "/static/css/mapa.css",
                 "/static/vendor/fuentes/inter-latin-wght-normal.woff2"):
        assert cliente.get(ruta).status_code == 200, ruta
