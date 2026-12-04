"""Páginas del admin: entrar, salir, el panel y el modo pitch. Lo que hace el panel está en admin_api.py."""
from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from .. import kpis
from ..i18n import IDIOMAS, TEXTOS, idioma, recordar
from ..models import ESTADOS_LEAD
from ..plantillas import plantillas
from ..seguridad import verificar_password
from ..sesion import es_admin, iniciar, mismo_origen
from ..simulador import VELOCIDAD_MAX, VELOCIDAD_MIN
from .publico import enlace_publico

router = APIRouter(prefix="/admin", include_in_schema=False)
log = logging.getLogger("hueco.admin")

ESCALA_CM = 300  # el medidor llega hasta aquí: el sketch descarta lecturas de 300 cm o más
# Las páginas del admin no se guardan en caché ni se pueden meter dentro de otra web
CABECERAS = {"Cache-Control": "no-store", "X-Frame-Options": "DENY", "Referrer-Policy": "same-origin"}


def _ip(request: Request) -> str:
    return request.client.host if request.client else "desconocida"


def _pagina_entrar(request: Request, error: str = "", codigo: int = 200) -> Response:
    contexto = {"configurada": bool(request.app.state.ajustes.admin_password_hash), "error": error}
    return plantillas.TemplateResponse(request, "admin_entrar.html", contexto, status_code=codigo, headers=CABECERAS)


@router.get("", response_class=HTMLResponse)
def panel(request: Request) -> Response:
    if not es_admin(request):
        return RedirectResponse("/admin/entrar", status.HTTP_303_SEE_OTHER)
    st = request.app.state
    ajustes = st.ajustes
    # Lo que necesita admin.js para arrancar (va en un <script type="application/json">)
    config_js = {
        "barrio": {k: st.barrio[k] for k in ("centro", "zoom", "punto_partida")},
        "sensor_fisico": ajustes.sensor_fisico_id,
        "umbral_cm": ajustes.umbral_cm,  # solo para dibujar la línea: el umbral lo aplica el Arduino
        "escala_cm": ESCALA_CM,
        "velocidad": {"min": VELOCIDAD_MIN, "max": VELOCIDAD_MAX, "env": ajustes.sim_velocidad},
        "estados_lead": list(ESTADOS_LEAD),
    }
    contexto = {"config_js": config_js, "sensor_fisico": ajustes.sensor_fisico_id, "umbral_cm": ajustes.umbral_cm,
                "montaje": st.placa.montaje, "escala_cm": ESCALA_CM}
    return plantillas.TemplateResponse(request, "admin.html", contexto, headers=CABECERAS)


# Textos del mapa que también usa el modo pitch
CLAVES_JS_PITCH = ("libre", "ocupada", "sin_dato", "libres_n", "de_total", "en_vivo", "reconectando",
                   "estado_directo", "estado_virtual", "estado_sin_senal", "estado_buscando", "sin_eco",
                   "honesto_directo", "honesto_virtual", "acercar", "alejar")


@router.get("/pitch", response_class=HTMLResponse)
def pitch(request: Request) -> Response:
    """Modo pitch: el plano de Russafa a pantalla completa para el proyector (ES/EN; el día 14, en inglés).

    Solo para el equipo: enseña lo mismo que el mapa público, pero a escala de sala, con los KPIs
    estimados (cada uno con su fórmula) y la plaza física en grande cuando cambia.
    """
    if not es_admin(request):
        return RedirectResponse("/admin/entrar", status.HTTP_303_SEE_OTHER)
    lang = idioma(request)
    st = request.app.state
    textos = TEXTOS[lang]
    resumen, placa = st.estado.resumen(), st.placa.publico()
    url_mapa, solo_local = enlace_publico(request, "/mapa")
    config_js = {
        "lang": lang,
        "t": {**{k: textos["js"][k] for k in CLAVES_JS_PITCH}, **textos["pitch_js"]},
        "barrio": {k: st.barrio[k] for k in ("centro", "zoom", "punto_partida")},
        "sensor_fisico": st.ajustes.sensor_fisico_id,
        "umbral_cm": st.ajustes.umbral_cm,   # solo para dibujar la marca: el umbral lo aplica el Arduino
        "escala_cm": ESCALA_CM,
        "inicial": {"libres": resumen["libres"], "total": resumen["total"]},
        "placa": placa,
        "supuestos": kpis.supuestos_publicos(),
    }
    contexto = {
        "lang": lang, "t": textos, "idiomas": IDIOMAS, "config_js": config_js, "resumen": resumen,
        "sensor_fisico": st.ajustes.sensor_fisico_id, "umbral_cm": st.ajustes.umbral_cm, "escala_cm": ESCALA_CM,
        "umbral_pct": round(min(st.ajustes.umbral_cm, ESCALA_CM) / ESCALA_CM * 100, 2),
        "supuestos": kpis.supuestos_publicos(),
        "url_mapa": url_mapa, "url_corta": url_mapa.split("://", 1)[-1], "solo_local": solo_local,
    }
    respuesta = plantillas.TemplateResponse(request, "pitch.html", contexto, headers=CABECERAS)
    return recordar(request, respuesta, lang)


@router.get("/entrar", response_class=HTMLResponse)
def entrar_formulario(request: Request) -> Response:
    if es_admin(request):
        return RedirectResponse("/admin", status.HTTP_303_SEE_OTHER)
    return _pagina_entrar(request)


@router.post("/entrar")
async def entrar(request: Request, password: str = Form("")) -> Response:
    st = request.app.state
    ip = _ip(request)
    if not mismo_origen(request):
        return _pagina_entrar(request, "Esta petición no sale de la web de HUECO.", status.HTTP_403_FORBIDDEN)
    espera = st.freno.espera_s(ip)
    if espera:
        return _pagina_entrar(request, f"Demasiados intentos seguidos. Espera {espera} s y vuelve a probar.",
                              status.HTTP_429_TOO_MANY_REQUESTS)
    if not st.ajustes.admin_password_hash:
        return _pagina_entrar(request, codigo=status.HTTP_503_SERVICE_UNAVAILABLE)
    # scrypt tarda unos 50 ms: se calcula fuera del bucle para no frenar el tiempo real
    correcta = len(password) <= 200 and await asyncio.to_thread(
        verificar_password, password, st.ajustes.admin_password_hash)
    if not correcta:
        st.freno.fallo(ip)
        log.warning("Contraseña del admin incorrecta (desde %s)", ip)
        return _pagina_entrar(request, "Contraseña incorrecta.", status.HTTP_401_UNAUTHORIZED)
    st.freno.acierto(ip)
    iniciar(request)
    log.info("Sesión del admin iniciada (desde %s)", ip)
    return RedirectResponse("/admin", status.HTTP_303_SEE_OTHER)


@router.post("/salir")
def salir(request: Request) -> Response:
    if mismo_origen(request):
        request.session.clear()
    return RedirectResponse("/admin/entrar", status.HTTP_303_SEE_OTHER)
