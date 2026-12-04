"""Páginas públicas: la landing (con el formulario de piloto), el mapa «Encuentra hueco», su QR y el favicon."""
from __future__ import annotations

import io
import json
import logging
from typing import Any

import segno
from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response

from .. import kpis, leads
from ..config import RAIZ
from ..i18n import IDIOMAS, TEXTOS, idioma, recordar
from ..plantillas import plantillas
from ..sesion import mismo_origen
from ..tiempo_real import ADMIN

router = APIRouter(include_in_schema=False)
log = logging.getLogger("hueco.landing")

LOCALES = {"localhost", "127.0.0.1", "::1"}
MARCA = RAIZ / "assets" / "brand"


def enlace_publico(request: Request, ruta: str) -> tuple[str, bool]:
    """URL con la que otros dispositivos llegan a `ruta`, y si solo sirve en este ordenador.

    Orden: URL_PUBLICA del .env (p. ej. el túnel del día 14) → la dirección por la que ya ha
    llegado esta visita, si no es local → la de la Wi-Fi que pone `run.py --lan` → la local.
    """
    ajustes = request.app.state.ajustes
    if ajustes.url_publica:
        return ajustes.url_publica.rstrip("/") + ruta, False
    if (request.url.hostname or "") not in LOCALES:
        return str(request.base_url).rstrip("/") + ruta, False
    if ajustes.url_lan:
        return ajustes.url_lan.rstrip("/") + ruta, False
    return str(request.base_url).rstrip("/") + ruta, True


# Textos del mapa que también usa la landing en vivo (la tira de Russafa y la plaza física)
CLAVES_JS_LANDING = ("en_vivo", "reconectando", "libres_n", "de_total", "honesto_directo", "honesto_virtual",
                     "estado_directo", "estado_virtual", "estado_sin_senal", "estado_buscando", "sin_eco")

# Marcas sobre la foto del aparcamiento (apartado «El problema»): plazas medidas a ojo sobre el recorte
# de static/img/aparcamiento-noche-*.jpg, en % del ancho y del alto. Son de ejemplo (la foto no es Russafa).
# (x, y, libre)
PLAZAS_FOTO = [
    (24.0, 7.0, False), (24.7, 15.5, False), (24.0, 24.5, False),
    (37.3, 8.0, False), (35.7, 17.0, False), (35.7, 25.0, False),
    (22.0, 81.8, False), (22.7, 90.5, False), (36.3, 82.5, False), (35.3, 92.0, False),
    (63.0, 8.3, False), (65.7, 16.5, False), (63.7, 25.5, True),
    (78.0, 7.5, True), (78.0, 16.5, True), (78.0, 23.0, False),
    (64.7, 82.2, False), (64.5, 92.0, False), (78.0, 81.0, True), (78.0, 90.0, True),
]
DESTINO_FOTO = (63.7, 25.5)   # la libre más cercana al coche que da vueltas

# El equipo (los nombres no se traducen; apellido, fotos y roles están pendientes en i18n)
EQUIPO = [("Dani", "D", True), ("Pablo Jordán", "PJ", False), ("Nicolás Broseta", "NB", False),
          ("Antonio Sánchez", "AS", False)]


@router.get("/", response_class=HTMLResponse)
def inicio(request: Request):
    """La landing para ayuntamientos: expediente con el prototipo en vivo y el formulario de piloto."""
    lang = idioma(request)
    st = request.app.state
    textos = TEXTOS[lang]
    resumen, placa = st.estado.resumen(), st.placa.publico()
    url_mapa, solo_local = enlace_publico(request, "/mapa")
    config_js = {
        "lang": lang,
        "t": {**{k: textos["js"][k] for k in CLAVES_JS_LANDING}, **textos["landing_js"]},
        "umbral_cm": st.ajustes.umbral_cm,   # solo para el diagrama: el umbral lo aplica el Arduino
        "sensor_fisico": st.ajustes.sensor_fisico_id,
        "inicial": {"libres": resumen["libres"], "total": resumen["total"]},
        "placa": placa,
        "piloto_ok": request.query_params.get("piloto") == "gracias",
    }
    contexto = {
        "lang": lang, "t": textos, "idiomas": IDIOMAS, "config_js": config_js,
        "resumen": resumen, "en_directo": placa["en_directo"], "sensor_fisico": st.ajustes.sensor_fisico_id,
        "umbral_cm": st.ajustes.umbral_cm, "equipo": EQUIPO, "plazas_foto": PLAZAS_FOTO, "destino_foto": DESTINO_FOTO,
        "url_mapa": url_mapa, "url_corta": url_mapa.split("://", 1)[-1], "solo_local": solo_local,
        "supuestos": kpis.supuestos_publicos(),   # la fórmula del CO₂ (apartado ODS), igual que en el pitch
        # Sin JavaScript, el formulario vuelve aquí con ?piloto=gracias|error
        "resultado_piloto": request.query_params.get("piloto"),
    }
    return recordar(request, plantillas.TemplateResponse(request, "landing.html", contexto), lang)


def _respuesta_piloto(con_js: bool, codigo: int, cuerpo: dict[str, Any], lang: str) -> Response:
    """Con JavaScript, JSON; sin JavaScript, de vuelta a la landing, al formulario, con el resultado."""
    if con_js:
        return JSONResponse(cuerpo, status_code=codigo)
    resultado = "gracias" if codigo < 300 else "error"
    return RedirectResponse(f"/?lang={lang}&piloto={resultado}#piloto", status_code=303)


@router.post("/piloto")
async def solicitar_piloto(request: Request) -> Response:
    """Formulario «Solicita un piloto»: guarda el lead y avisa al panel al momento.

    Es `async` para correr en el bucle de la web, el que habla con los WebSocket del panel.
    Defensas: tiene que venir de esta misma web, una trampa para robots (el campo «web», oculto)
    y un límite de envíos por IP.
    """
    st = request.app.state
    con_js = request.headers.get("content-type", "").startswith("application/json")
    lang = idioma(request)
    if not mismo_origen(request):
        return _respuesta_piloto(con_js, 403, {"error": "origen"}, lang)
    ip = request.client.host if request.client else "?"
    if not st.freno_piloto.puede(ip):
        return _respuesta_piloto(con_js, 429, {"error": "espera"}, lang)
    try:
        datos = await request.json() if con_js else dict(await request.form())
    except (ValueError, json.JSONDecodeError):
        datos = None
    if not isinstance(datos, dict):
        return _respuesta_piloto(con_js, 400, {"error": "formato"}, lang)
    if datos.get("idioma") in IDIOMAS:
        lang = datos["idioma"]

    if str(datos.get("web") or "").strip():
        # Un humano nunca ve ese campo: si viene relleno es un robot. Se le dice que sí y no se guarda.
        st.freno_piloto.anotar(ip)
        log.info("Solicitud de piloto descartada: la trampa para robots estaba rellena")
        return _respuesta_piloto(con_js, 201, {"ok": True}, lang)

    valores, errores = leads.validar_solicitud(datos)
    if errores:
        return _respuesta_piloto(con_js, 422, {"errores": errores}, lang)
    lead = leads.crear(**valores, idioma=lang)
    st.freno_piloto.anotar(ip)
    log.info("Nueva solicitud de piloto: %s", lead.ayuntamiento)
    st.hub.emitir(ADMIN, "leads", leads.contar())
    st.hub.emitir(ADMIN, "lead_nuevo", {"id": lead.id, "ayuntamiento": lead.ayuntamiento})
    return _respuesta_piloto(con_js, 201, {"ok": True}, lang)


ESCALA_CM = 300  # el medidor llega hasta aquí: el sketch descarta lecturas de 300 cm o más


@router.get("/mapa", response_class=HTMLResponse)
def mapa(request: Request):
    lang = idioma(request)
    st = request.app.state
    url_mapa, solo_local = enlace_publico(request, "/mapa")
    resumen, placa = st.estado.resumen(), st.placa.publico()
    # Lo que necesita mapa.js para arrancar (va en un <script type="application/json">)
    config_js = {
        "lang": lang, "t": TEXTOS[lang]["js"],
        "barrio": {k: st.barrio[k] for k in ("centro", "zoom", "punto_partida")},
        "sensor_fisico": st.ajustes.sensor_fisico_id,
        "umbral_cm": st.ajustes.umbral_cm,  # solo para dibujar la marca: el umbral lo aplica el Arduino
        "escala_cm": ESCALA_CM,
        "inicial": {"libres": resumen["libres"], "total": resumen["total"]},
        "placa": placa,
    }
    contexto = {
        "lang": lang, "t": TEXTOS[lang], "idiomas": IDIOMAS, "config_js": config_js,
        "resumen": resumen, "en_directo": placa["en_directo"],
        "sensor_fisico": st.ajustes.sensor_fisico_id, "umbral_cm": st.ajustes.umbral_cm,
        "umbral_pct": round(min(st.ajustes.umbral_cm, ESCALA_CM) / ESCALA_CM * 100, 2), "escala_cm": ESCALA_CM,
        "url_mapa": url_mapa, "url_corta": url_mapa.split("://", 1)[-1], "solo_local": solo_local,
    }
    return recordar(request, plantillas.TemplateResponse(request, "mapa.html", contexto), lang)


@router.get("/qr/mapa.svg")
def qr_mapa(request: Request) -> Response:
    """Código QR que abre el mapa en el móvil (azul marino sobre blanco roto, como la marca)."""
    url, _ = enlace_publico(request, "/mapa")
    salida = io.BytesIO()
    segno.make(url, error="m").save(salida, kind="svg", dark="#0F1B2D", light="#F6F7F4", border=2,
                                    omitsize=True, xmldecl=False, title=url)
    return Response(salida.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@router.get("/favicon.ico")
def favicon() -> FileResponse:
    return FileResponse(MARCA / "favicon-32.png", media_type="image/png")
