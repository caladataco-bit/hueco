"""Páginas públicas: el mapa «Encuentra hueco», su QR y el favicon."""
from __future__ import annotations

import io

import segno
from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, Response

from ..config import RAIZ
from ..i18n import IDIOMAS, TEXTOS, idioma, recordar
from ..plantillas import plantillas

router = APIRouter(include_in_schema=False)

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


@router.get("/", response_class=HTMLResponse)
def inicio(request: Request):
    # Página provisional: en la fase 5 se sustituye por la landing
    return plantillas.TemplateResponse(request, "provisional.html", {})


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
