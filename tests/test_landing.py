"""Landing para ayuntamientos: la página en los dos idiomas y el formulario «Solicita un piloto»."""
from __future__ import annotations

import re

import pytest

from app.i18n import TEXTOS

MISMA_WEB = {"Origin": "http://testserver"}   # lo que manda el navegador desde la propia landing
SOLICITUD = {"ayuntamiento": "  Ajuntament   de Prova ", "nombre": "Laura Prueba", "email": "laura@example.com",
             "plazas_estimadas": "1.200", "mensaje": "  Calle de Cadis  ", "acepto": True}
APARTADOS = ("problema", "como", "producto", "frente", "ods", "equipo", "piloto")


def leads_guardados(cliente) -> list[dict]:
    from app import leads

    return cliente.portal.call(leads.listar)


def avisos_al_panel(cliente, monkeypatch) -> list[tuple[str, dict]]:
    """Apunta lo que la web manda al panel por WebSocket (sin tener que abrir el panel)."""
    from app.tiempo_real import ADMIN

    enviados: list[tuple[str, dict]] = []
    hub = cliente.app.state.hub
    original = hub.emitir

    def emitir(canal, tipo, datos):
        if canal == ADMIN:
            enviados.append((tipo, datos))
        return original(canal, tipo, datos)

    monkeypatch.setattr(hub, "emitir", emitir)
    return enviados


# ---------- La página ----------
@pytest.mark.parametrize("lang", ["es", "en"])
def test_landing_en_los_dos_idiomas(cliente, lang):
    r = cliente.get(f"/?lang={lang}")
    assert r.status_code == 200
    html = r.text
    textos = TEXTOS[lang]["landing"]
    assert f'<html lang="{lang}"' in html
    assert textos["h1"] in html and textos["piloto_h2"] in html
    for apartado in APARTADOS:
        assert f'id="{apartado}"' in html and f'href="#{apartado}"' in html
    # El formulario funciona también sin JavaScript (POST normal a /piloto) y lleva la trampa para robots
    assert 'action="/piloto"' in html and 'name="acepto"' in html and 'name="web"' in html
    # Datos honestos: sin placa, la franja en vivo dice que todo es simulado
    assert TEXTOS[lang]["js"]["honesto_virtual"].split("{")[0] in html
    assert "pexels.com/photo/" in html   # el crédito de la foto


def test_lo_que_falta_va_marcado(cliente):
    html = cliente.get("/").text
    marcas = re.findall(r'<mark class="pendiente">\[(?:PENDIENTE|FOTO): [^\]]+\]</mark>', html)
    assert len(marcas) >= 10
    assert '<mark class="pendiente">[PENDIENTE: rol]</mark>' in html
    # Ningún [PENDIENTE: …] o [FOTO: …] se queda sin su marca
    assert len(re.findall(r"\[(?:PENDIENTE|FOTO): ", html)) == len(marcas)


VEHICULOS_DIA = 150_000   # estimación propia del equipo: la primera cifra del problema


@pytest.mark.parametrize("lang", ["es", "en"])
def test_cifras_del_problema_cuadran_con_los_kpis(cliente, lang):
    """Las cifras del problema usan los mismos km y g de CO₂ por km que la fórmula del CO₂ (app/kpis.py):
    la página no puede decir dos cosas distintas. Si cambia un supuesto, hay que cambiar estos textos."""
    from app import kpis
    from app.plantillas import numero

    km, g = kpis.SUPUESTOS["km_vuelta"].valor, kpis.SUPUESTOS["g_co2_km"].valor
    toneladas = round(VEHICULOS_DIA * km * g / 1_000_000)   # gramos → toneladas
    miles, km_txt, g_txt = numero(VEHICULOS_DIA, lang), numero(km, lang), numero(g, lang)
    vehiculos, recorrido, emisiones = (c["valor"] for c in TEXTOS[lang]["landing"]["cifras"])
    assert vehiculos.startswith(f"≈ {miles} ")
    assert recorrido.startswith(f"≈ {km_txt} km ")
    assert emisiones.startswith(f"≈ {toneladas} t ") and f"({miles} × {km_txt} km × {g_txt} g/km)" in emisiones
    html = cliente.get(f"/?lang={lang}").text
    assert vehiculos in html and recorrido in html and emisiones in html


def test_precio_piloto_y_equipo(cliente):
    assert 50 * 150 + 50 * 3 * 12 == 9_300   # piloto tipo: 50 plazas × (150 € + 3 € × 12 meses), sin IVA
    # Los espacios duros (que «9.300 € sin IVA» no se parta) cuentan como espacios normales
    es, en = (cliente.get(f"/?lang={lang}").text.replace(" ", " ") for lang in ("es", "en"))
    assert "150 € por plaza" in es and "9.300 €" in es and "NB-IoT" in es
    assert "€150 per spot" in en and "€9,300" in en and "NB-IoT" in en
    assert "Dani Talayero" in es and "Dani Talayero" in en


def test_marcar_pendientes_escapa_el_texto():
    from app.plantillas import marcar_pendientes

    marcado = marcar_pendientes('<b>Precio</b>: [PENDIENTE: precio por plaza] y [FOTO: carcasa]')
    assert str(marcado) == ('&lt;b&gt;Precio&lt;/b&gt;: <mark class="pendiente">[PENDIENTE: precio por plaza]</mark>'
                            ' y <mark class="pendiente">[FOTO: carcasa]</mark>')


# ---------- El formulario ----------
def test_solicitud_se_guarda_y_avisa_al_panel(cliente, monkeypatch):
    avisos = avisos_al_panel(cliente, monkeypatch)
    r = cliente.post("/piloto", json={**SOLICITUD, "idioma": "en"}, headers=MISMA_WEB)
    assert r.status_code == 201 and r.json() == {"ok": True}

    [lead] = leads_guardados(cliente)
    assert lead["ayuntamiento"] == "Ajuntament de Prova"   # sin espacios de más
    assert lead["plazas_estimadas"] == 1200                 # «1.200» se entiende como mil doscientas
    assert lead["mensaje"] == "Calle de Cadis"
    assert lead["idioma"] == "en" and lead["estado"] == "nuevo" and lead["cargo"] == ""

    tipos = dict(avisos)
    assert tipos["lead_nuevo"] == {"id": lead["id"], "ayuntamiento": "Ajuntament de Prova"}
    assert tipos["leads"]["nuevo"] == 1 and tipos["leads"]["total"] == 1


def test_solicitud_con_errores_no_se_guarda(cliente):
    r = cliente.post("/piloto", json={}, headers=MISMA_WEB)
    assert r.status_code == 422
    assert r.json()["errores"] == {"ayuntamiento": "requerido", "nombre": "requerido", "email": "requerido",
                                   "acepto": "consentimiento"}

    malos = {"ayuntamiento": "V", "nombre": "Laura", "email": "laura@", "telefono": "llámame",
             "plazas_estimadas": "muchas", "mensaje": "x" * 2001, "acepto": "no"}
    r = cliente.post("/piloto", json=malos, headers=MISMA_WEB)
    assert r.status_code == 422
    assert r.json()["errores"] == {"ayuntamiento": "corto", "email": "email", "telefono": "telefono",
                                   "plazas_estimadas": "numero", "mensaje": "largo", "acepto": "consentimiento"}

    assert cliente.post("/piloto", content=b"{no es json", headers={**MISMA_WEB, "Content-Type": "application/json"}
                        ).status_code == 400
    assert leads_guardados(cliente) == []


def test_trampa_para_robots(cliente):
    r = cliente.post("/piloto", json={**SOLICITUD, "web": "http://spam.example"}, headers=MISMA_WEB)
    assert r.status_code == 201        # al robot se le dice que sí…
    assert leads_guardados(cliente) == []   # …pero no se guarda nada


def test_solicitud_desde_otra_web(cliente):
    r = cliente.post("/piloto", json=SOLICITUD, headers={"Origin": "https://otra-web.example"})
    assert r.status_code == 403
    assert leads_guardados(cliente) == []


def test_limite_de_envios(cliente):
    from app.leads import FrenoEnvios

    cliente.app.state.freno_piloto = FrenoEnvios(por_ip=2)
    # Los envíos con errores no gastan cupo: quien se equivoca puede corregirlo
    for _ in range(3):
        assert cliente.post("/piloto", json={}, headers=MISMA_WEB).status_code == 422
    assert cliente.post("/piloto", json=SOLICITUD, headers=MISMA_WEB).status_code == 201
    assert cliente.post("/piloto", json=SOLICITUD, headers=MISMA_WEB).status_code == 201
    assert cliente.post("/piloto", json=SOLICITUD, headers=MISMA_WEB).status_code == 429
    assert len(leads_guardados(cliente)) == 2


def test_freno_de_envios_por_ip_y_en_total():
    from app.leads import FrenoEnvios

    reloj = [0.0]
    freno = FrenoEnvios(por_ip=2, ventana_s=600, total=3, reloj=lambda: reloj[0])
    for _ in range(2):
        assert freno.puede("1.1.1.1")
        freno.anotar("1.1.1.1")
    assert not freno.puede("1.1.1.1")      # esa IP ya ha llegado a su cupo
    assert freno.puede("2.2.2.2")          # otra IP, sí
    freno.anotar("2.2.2.2")
    assert not freno.puede("3.3.3.3")      # el total por hora (3) también se ha llenado
    reloj[0] = 601
    assert not freno.puede("3.3.3.3")      # la ventana de la IP ha pasado, pero no la hora del total
    reloj[0] = 3601
    assert freno.puede("1.1.1.1") and freno.puede("3.3.3.3")


def test_formulario_sin_javascript(cliente):
    datos = {**SOLICITUD, "acepto": "on", "idioma": "es"}   # así llega una casilla marcada en un POST normal
    r = cliente.post("/piloto", data=datos, headers=MISMA_WEB, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/?lang=es&piloto=gracias#piloto"
    assert len(leads_guardados(cliente)) == 1

    pagina = cliente.get("/?lang=es&piloto=gracias").text
    ok = re.search(r'<div class="piloto__ok"[^>]*>', pagina).group(0)
    assert "x-cloak" not in ok                                  # se ve el «Solicitud recibida»
    assert re.search(r'<form class="formulario"[^>]*style="display: none"', pagina)

    r = cliente.post("/piloto", data={"nombre": "Laura"}, headers=MISMA_WEB, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/?lang=es&piloto=error#piloto"
    pagina = cliente.get("/?lang=es&piloto=error").text
    assert TEXTOS["es"]["landing"]["error_formulario"] in pagina
