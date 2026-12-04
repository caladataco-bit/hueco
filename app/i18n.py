"""Textos de la parte pública en español e inglés (el pitch es en inglés).

El idioma se elige con `?lang=es|en` (se recuerda en una cookie); si no, el del navegador.
Las plantillas usan `t.<sección>.<clave>`; lo que cambia en vivo (avisos, distancias, tiempos)
viaja a JavaScript en `t.js`.
"""
from __future__ import annotations

from typing import Any

from fastapi import Request

IDIOMAS = ("es", "en")
COOKIE = "hueco_idioma"

TEXTOS: dict[str, dict[str, Any]] = {
    "es": {
        "comun": {
            "descripcion": "Plazas de aparcamiento libres en tiempo real en Russafa (València).",
            "idioma": "Idioma",
            "en_vivo": "En vivo",
            "reconectando": "Reconectando…",
        },
        "mapa": {
            "titulo": "Encuentra hueco",
            "titulo_pagina": "Encuentra hueco · HUECO",
            "mapa": "Mapa de plazas de Russafa",
            "panel": "Plazas libres",
            "llevame": "Llévame a la más cercana",
            "calles": "Libres por calle",
            "pie_datos": "Calles: © OpenStreetMap (ODbL).",
            "fisico": "Sensor físico",
            "fisico_explica": "Un Arduino con un sensor de ultrasonidos decide si hay coche; la web solo lo cuenta.",
            "fisico_mide": "Mide",
            "fisico_umbral": "umbral del sensor",
            "leyenda": "Leyenda",
            "qr": "Ábrelo en tu móvil",
            "qr_local": "Este enlace solo funciona en este ordenador. Arranca con «python3 run.py --lan» o pon URL_PUBLICA en .env.",
            "sonido": "Avisarme con un sonido",
            "sin_js": "Este mapa necesita JavaScript para mostrar las plazas en directo.",
        },
        "js": {
            "libre": "Libre", "ocupada": "Ocupada", "sin_dato": "Sin dato",
            "libres_n": ["plaza libre", "plazas libres"],
            "en_barrio": "en Russafa",
            "ninguna": "Ninguna plaza libre",
            "ninguna_sub": "Te aviso en cuanto se libere una.",
            "de_total": "de {total}",
            "actualizado": "actualizado {hace}",
            "libres_calle": ["libre", "libres"],
            "completo": "Completo",
            "fila_label": "{calle}: {libres} de {total} libres; la más cercana a {distancia}",
            "fila_label_completa": "{calle}: completa ({total} plazas)",
            "buscando": "Buscando la más cercana…",
            "destino": "Tu plaza",
            "destino_titulo": "Plaza libre más cercana",
            "en_linea_recta": "a {distancia} en línea recta desde {origen}",
            "origen_ti": "tu ubicación",
            "origen_mercat": "el Mercat de Russafa",
            "ruta": "Abrir ruta en Google Maps",
            "otra": "Otra plaza",
            "cerrar": "Cerrar",
            "ocupada_hace": "Se ha ocupado {hace}",
            "siguiente": "Ir a la siguiente",
            "privacidad": "Tu ubicación no sale de tu móvil.",
            "geo_no": "Sin acceso a tu ubicación.",
            "geo_lejos": "Estás fuera de Russafa.",
            "geo_error": "No he podido saber dónde estás.",
            "liberada": "Se acaba de liberar una plaza",
            "liberada_dist": "{calle} · a {distancia}",
            "ir": "Ir",
            "estado_directo": "EN DIRECTO",
            "estado_virtual": "VIRTUAL · simulado",
            "estado_sin_senal": "SIN SEÑAL",
            "estado_buscando": "BUSCANDO PLACA…",
            "sin_eco": "sin eco",
            "tu": "Tú",
            "mercat": "Mercat",
            "plaza_label": "Plaza {estado} en {calle}",
            "en_vivo": "En vivo", "reconectando": "Reconectando…",
            "asa_abrir": "Ver todas las calles", "asa_cerrar": "Ver más mapa",
            "calles_orden_mercat": "Más cerca del Mercat de Russafa, primero",
            "calles_orden_ti": "Más cerca de ti, primero",
            "ver_todo": "Ver todo Russafa",
            "ver_en_mapa": "Ver en el mapa",
            "medidor_label": "El sensor mide {medida}; su umbral es {umbral} cm",
            "tooltip_hace": "cambió {hace}",
            "sensor_fisico": "Sensor físico",
            "simulada": "Simulada",
            "acercar": "Acercar", "alejar": "Alejar",
            "honesto_directo": "Demo: plazas simuladas, salvo el sensor físico {sensor}, en directo.",
            "honesto_virtual": "Demo: todas las plazas son simuladas (placa física sin conectar).",
        },
    },
    "en": {
        "comun": {
            "descripcion": "Free on-street parking in real time in Russafa (Valencia).",
            "idioma": "Language",
            "en_vivo": "Live",
            "reconectando": "Reconnecting…",
        },
        "mapa": {
            "titulo": "Find a spot",
            "titulo_pagina": "Find a spot · HUECO",
            "mapa": "Map of parking spots in Russafa",
            "panel": "Free spots",
            "llevame": "Take me to the nearest one",
            "calles": "Free spots by street",
            "pie_datos": "Streets: © OpenStreetMap (ODbL).",
            "fisico": "Physical sensor",
            "fisico_explica": "An Arduino with an ultrasonic sensor decides whether a car is there; the web just reports it.",
            "fisico_mide": "Reads",
            "fisico_umbral": "sensor threshold",
            "leyenda": "Legend",
            "qr": "Open it on your phone",
            "qr_local": "This link only works on this computer. Start with “python3 run.py --lan” or set URL_PUBLICA in .env.",
            "sonido": "Play a sound when a spot opens up",
            "sin_js": "This map needs JavaScript to show live parking spots.",
        },
        "js": {
            "libre": "Free", "ocupada": "Taken", "sin_dato": "No data",
            "libres_n": ["free spot", "free spots"],
            "en_barrio": "in Russafa",
            "ninguna": "No free spots",
            "ninguna_sub": "We'll let you know as soon as one opens up.",
            "de_total": "of {total}",
            "actualizado": "updated {hace}",
            "libres_calle": ["free", "free"],
            "completo": "Full",
            "fila_label": "{calle}: {libres} of {total} free; nearest {distancia} away",
            "fila_label_completa": "{calle}: full ({total} spots)",
            "buscando": "Finding the nearest one…",
            "destino": "Your spot",
            "destino_titulo": "Nearest free spot",
            "en_linea_recta": "{distancia} away as the crow flies from {origen}",
            "origen_ti": "your location",
            "origen_mercat": "Mercat de Russafa",
            "ruta": "Open route in Google Maps",
            "otra": "Another spot",
            "cerrar": "Close",
            "ocupada_hace": "Taken {hace}",
            "siguiente": "Go to the next one",
            "privacidad": "Your location never leaves your phone.",
            "geo_no": "No access to your location.",
            "geo_lejos": "You're outside Russafa.",
            "geo_error": "Couldn't get your location.",
            "liberada": "A spot just opened up",
            "liberada_dist": "{calle} · {distancia} away",
            "ir": "Go",
            "estado_directo": "LIVE",
            "estado_virtual": "VIRTUAL · simulated",
            "estado_sin_senal": "NO SIGNAL",
            "estado_buscando": "LOOKING FOR THE BOARD…",
            "sin_eco": "no echo",
            "tu": "You",
            "mercat": "Mercat",
            "plaza_label": "{estado} spot on {calle}",
            "en_vivo": "Live", "reconectando": "Reconnecting…",
            "asa_abrir": "See every street", "asa_cerrar": "Show more map",
            "calles_orden_mercat": "Closest to Mercat de Russafa first",
            "calles_orden_ti": "Closest to you first",
            "ver_todo": "Show all of Russafa",
            "ver_en_mapa": "Show on the map",
            "medidor_label": "The sensor reads {medida}; its threshold is {umbral} cm",
            "tooltip_hace": "changed {hace}",
            "sensor_fisico": "Physical sensor",
            "simulada": "Simulated",
            "acercar": "Zoom in", "alejar": "Zoom out",
            "honesto_directo": "Demo: simulated spots, except the physical sensor {sensor}, live.",
            "honesto_virtual": "Demo: every spot is simulated (physical board not connected).",
        },
    },
}


def idioma(request: Request) -> str:
    """`?lang=` manda; si no, la cookie; si no, el idioma del navegador; si no, español."""
    pedido = request.query_params.get("lang")
    if pedido in IDIOMAS:
        return pedido
    guardado = request.cookies.get(COOKIE)
    if guardado in IDIOMAS:
        return guardado
    for parte in request.headers.get("accept-language", "").split(","):
        codigo = parte.split(";")[0].strip().lower()[:2]
        if codigo in IDIOMAS:
            return codigo
    return "es"


def recordar(request: Request, respuesta: Any, lang: str) -> Any:
    """Si el idioma se ha elegido a mano (?lang=), se guarda para las siguientes visitas."""
    if request.query_params.get("lang") in IDIOMAS:
        respuesta.set_cookie(COOKIE, lang, max_age=365 * 24 * 3600, samesite="lax")
    return respuesta
