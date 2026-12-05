"""Modo pitch: solo para el equipo, KPIs estimados sin cifras inventadas y la mano virtual para ensayar."""
from __future__ import annotations

import json
import re
import time
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import kpis
from app.i18n import TEXTOS

CLAVE = "clave-de-prueba-123"  # contraseña SOLO para los tests (en la web real la pone run.py)


@pytest.fixture()
def admin(entorno, monkeypatch):
    """La web con la sesión del admin ya iniciada."""
    from app.config import obtener_ajustes
    from app.main import app
    from app.seguridad import hash_password

    monkeypatch.setenv("ADMIN_PASSWORD_HASH", hash_password(CLAVE))
    obtener_ajustes.cache_clear()
    with TestClient(app) as c:
        r = c.post("/admin/entrar", data={"password": CLAVE}, follow_redirects=False)
        assert r.status_code == 303
        yield c


@pytest.fixture()
def sin_supuestos(monkeypatch):
    """Los tres supuestos vacíos, como cuando aún no hay fuente para ninguno."""
    monkeypatch.setattr(kpis, "SUPUESTOS", {
        clave: kpis.Supuesto(None) for clave in ("minutos_vuelta", "km_vuelta", "g_co2_km")
    })


@pytest.fixture()
def supuestos_de_prueba(monkeypatch):
    """Supuestos con valor y fuente inventados para el test (los de verdad están en app/kpis.py)."""
    monkeypatch.setattr(kpis, "SUPUESTOS", {
        "minutos_vuelta": kpis.Supuesto(5, "Estudio de prueba A, 2026"),
        "km_vuelta": kpis.Supuesto(1.5, "Estudio de prueba B, 2026"),
        "g_co2_km": kpis.Supuesto(120, "Estudio de prueba C, 2026"),
    })


def config_js(html: str) -> dict:
    return json.loads(re.search(r'<script type="application/json" id="config-pitch">(.*?)</script>', html, re.S).group(1))


def test_solo_para_el_equipo(cliente):
    r = cliente.get("/admin/pitch", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/admin/entrar"
    assert cliente.get("/admin/api/pitch", params={"desde": "2026-12-14T10:00:00+01:00"}).status_code == 401
    assert cliente.post("/admin/api/placa/virtual", json={"distancia_cm": 12}).status_code == 401


@pytest.mark.parametrize("lang", ["es", "en"])
def test_pitch_en_los_dos_idiomas(admin, lang):
    r = admin.get(f"/admin/pitch?lang={lang}")
    assert r.status_code == 200
    assert r.headers["cache-control"] == "no-store" and r.headers["x-frame-options"] == "DENY"
    html, textos = r.text, TEXTOS[lang]["pitch"]
    assert f'<html lang="{lang}"' in html and 'name="robots" content="noindex"' in html
    for clave in ("libres", "minutos", "co2", "fisico", "qr", "atajos"):
        assert textos[clave] in html
    assert 'src="/qr/mapa.svg"' in html and "HUE-000" in html
    # Lo simulado se dice: el tablero lleva sus etiquetas
    assert html.count('class="etiqueta-sim"') == 3
    datos = config_js(html)
    assert datos["lang"] == lang and datos["sensor_fisico"] == "HUE-000" and datos["umbral_cm"] == 40
    assert datos["t"]["mano_real"] == TEXTOS[lang]["pitch_js"]["mano_real"]


def test_sin_supuestos_no_hay_cifras_inventadas(admin, sin_supuestos):
    html = admin.get("/admin/pitch?lang=es").text
    # Ni minutos ni CO₂: «Falta un supuesto» y la fórmula enseña lo que falta, bien marcado
    assert 'x-digitos="textoMinutos"' not in html and 'x-digitos="textoCo2"' not in html
    assert html.count(TEXTOS["es"]["pitch"]["falta"]) == 2
    for clave in ("minutos_vuelta", "km_vuelta", "g_co2_km"):
        assert f'<mark class="pendiente">{TEXTOS["es"]["pitch"]["pendientes"][clave]}</mark>' in html
    assert html.count("[PENDIENTE: ") == html.count('<mark class="pendiente">[PENDIENTE: ')
    assert all(s["valor"] is None for s in config_js(html)["supuestos"].values())


def test_con_supuestos_salen_las_cifras_y_sus_fuentes(admin, supuestos_de_prueba):
    html = admin.get("/admin/pitch?lang=es").text
    assert 'x-digitos="textoMinutos"' in html and 'x-digitos="textoCo2"' in html
    assert TEXTOS["es"]["pitch"]["falta"] not in html and "[PENDIENTE: " not in html
    for fuente in ("Estudio de prueba A, 2026", "Estudio de prueba B, 2026", "Estudio de prueba C, 2026"):
        assert fuente in html
    assert config_js(html)["supuestos"]["km_vuelta"] == {"valor": 1.5, "fuente": "Estudio de prueba B, 2026"}


def test_los_supuestos_de_verdad_llevan_su_fuente(admin):
    """Los que enseña la web: cada uno con valor y con fuente, y la fuente se ve en el pitch y en la landing."""
    from markupsafe import escape

    for clave in ("minutos_vuelta", "km_vuelta", "g_co2_km"):
        s = kpis.SUPUESTOS[clave]
        assert s.valor is not None and s.valor > 0 and s.fuente.strip(), clave
    pitch = admin.get("/admin/pitch?lang=en").text
    assert "[PENDIENTE: " not in pitch and TEXTOS["en"]["pitch"]["falta"] not in pitch
    for s in kpis.SUPUESTOS.values():
        assert str(escape(s.fuente)) in pitch
    landing = admin.get("/?lang=es").text
    for clave in ("km_vuelta", "g_co2_km"):   # la landing solo enseña la fórmula del CO₂
        assert str(escape(kpis.SUPUESTOS[clave].fuente)) in landing


def test_estimar():
    vacio = {clave: kpis.Supuesto(None) for clave in ("minutos_vuelta", "km_vuelta", "g_co2_km")}
    assert kpis.estimar(10, vacio) == {"minutos": None, "co2_kg": None}
    llenos = {"minutos_vuelta": kpis.Supuesto(5), "km_vuelta": kpis.Supuesto(1.5), "g_co2_km": kpis.Supuesto(120)}
    assert kpis.estimar(10, llenos) == {"minutos": 50, "co2_kg": pytest.approx(1.8)}
    # Sin un supuesto del CO₂, no hay CO₂ (aunque haya minutos)
    assert kpis.estimar(10, {**llenos, "km_vuelta": kpis.Supuesto(None)}) == {"minutos": 50, "co2_kg": None}


def test_cuenta_los_aparcamientos_de_la_demo(admin, supuestos_de_prueba):
    from app.db import sesion
    from app.models import Evento
    from app.reloj import ahora

    # Mañana: así el simulador, que escribe en «ahora», no se cuela en la cuenta
    desde = ahora() + timedelta(days=1)
    momento = desde + timedelta(minutes=1)
    with sesion() as s:
        s.add_all([
            Evento(sensor_id="HUE-000", ts=momento, ocupada=True, origen="simulador"),
            Evento(sensor_id="HUE-000", ts=momento, ocupada=True, origen="virtual"),
            Evento(sensor_id="HUE-000", ts=momento, ocupada=True, origen="manual"),
            Evento(sensor_id="HUE-000", ts=momento, ocupada=False, origen="simulador"),       # liberar no cuenta
            Evento(sensor_id="HUE-000", ts=momento, ocupada=True, origen="historico"),        # el historial tampoco
            Evento(sensor_id="HUE-000", ts=desde - timedelta(minutes=1), ocupada=True, origen="simulador"),
        ])
        s.commit()
    assert kpis.contar_aparcamientos(desde) == 3
    datos = admin.get("/admin/api/pitch", params={"desde": desde.isoformat()}).json()
    assert datos["aparcamientos"] == 3
    assert datos["minutos"] == 15 and datos["co2_kg"] == pytest.approx(3 * 1.5 * 120 / 1000)


def test_desde_sin_zona_y_desde_mal_escrito(admin):
    datos = admin.get("/admin/api/pitch", params={"desde": "2026-12-14T10:00:00"}).json()
    assert datos["desde"].startswith("2026-12-14T10:00:00") and datos["desde"].endswith("+01:00")  # hora de València
    r = admin.get("/admin/api/pitch", params={"desde": "ayer"})
    assert r.status_code == 422 and "ISO 8601" in r.json()["detail"]


def esperar_fisica(cliente, ocupada: bool, cm: int, segundos: float = 6) -> None:
    """Espera a que HUE-000 diga lo que toca (con la distancia: los coches automáticos también ocupan)."""
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        fisica = next(p for p in cliente.get("/api/plazas").json() if p["id"] == "HUE-000")
        if fisica["ocupada"] is ocupada and fisica["distancia_cm"] == cm:
            return
        time.sleep(0.1)
    raise AssertionError(f"HUE-000 no pasó a ocupada={ocupada} a {cm} cm")


def test_mano_virtual(admin, monkeypatch):
    st = admin.app.state
    for _ in range(50):
        if st.placa.info()["virtual"]:
            break
        time.sleep(0.1)
    # Tapar: la placa virtual contesta como el sketch (OCUPADA:1 por debajo de 40 cm) y lo cuenta el panel
    assert admin.post("/admin/api/placa/virtual", json={"distancia_cm": 12}).json() == {"distancia_cm": 12}
    esperar_fisica(admin, True, 12)
    assert st.placa.info()["mano_cm"] == 12
    admin.post("/admin/api/placa/virtual", json={"distancia_cm": 200})
    esperar_fisica(admin, False, 200)
    # Vuelta a los coches automáticos
    admin.post("/admin/api/placa/virtual", json={"distancia_cm": None})
    assert st.placa.info()["mano_cm"] is None
    # Fuera de rango
    assert admin.post("/admin/api/placa/virtual", json={"distancia_cm": 301}).status_code == 422
    assert admin.post("/admin/api/placa/virtual", json={"distancia_cm": -1}).status_code == 422
    # Con el Arduino de verdad no hay mano virtual que valga
    monkeypatch.setattr(st.placa, "info", lambda: {"virtual": False})
    r = admin.post("/admin/api/placa/virtual", json={"distancia_cm": 12})
    assert r.status_code == 409 and "mano de verdad" in r.json()["detail"]


def test_el_panel_enlaza_el_modo_pitch(admin):
    html = admin.get("/admin").text
    assert 'href="/admin/pitch?lang=en"' in html and "Mano virtual" in html


def test_la_landing_usa_los_mismos_supuestos(cliente, supuestos_de_prueba):
    html = cliente.get("/?lang=es").text
    assert '<span class="formula__valor cifras">1,5</span>' in html
    assert '<span class="formula__valor cifras">120</span>' in html
    assert "Fuente de «km por vuelta»: Estudio de prueba B, 2026" in html
    # Las vueltas evitadas solo se sabrán en el piloto: siguen pendientes
    assert '<mark class="pendiente">[PENDIENTE: medidas en el piloto]</mark>' in html
    assert '<span class="formula__valor cifras">1.5</span>' in cliente.get("/?lang=en").text


def test_numeros_para_el_texto():
    from app.plantillas import numero

    assert numero(1.5, "es") == "1,5" and numero(1.5, "en") == "1.5"
    assert numero(1234.5, "es") == "1.234,5" and numero(1234.5, "en") == "1,234.5"
    assert numero(120, "es") == "120" and numero(0.25, "es") == "0,25"
