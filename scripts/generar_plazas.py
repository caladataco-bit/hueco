#!/usr/bin/env python3
"""Genera las plazas de HUECO sobre calles reales de Russafa (Valencia).

Lee la geometría de las calles de OpenStreetMap (API Overpass) y reparte las plazas a lo
largo de unas calles elegidas, desplazadas hacia el lado donde se aparca. Escribe:

  data/russafa.json            plazas (la física y las simuladas), centro del mapa y punto de partida
  data/russafa_calles.geojson  calles del barrio: el plano que dibuja el mapa (sin teselas de terceros)

Uso (solo hace falta volver a ejecutarlo si quieres cambiar de barrio o de calles):

  python3 scripts/generar_plazas.py                    # descarga los datos de Overpass
  python3 scripts/generar_plazas.py --osm datos.json   # usa un JSON de Overpass ya descargado

Datos © OpenStreetMap contributors, licencia ODbL. Solo usa la biblioteca estándar.
"""
from __future__ import annotations

import argparse
import json
import math
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

OVERPASS = "https://overpass-api.de/api/interpreter"
CONSULTA = """[out:json][timeout:60];
way["highway"~"^(residential|tertiary|secondary|unclassified|living_street)$"]["name"](39.4555,-0.3800,39.4655,-0.3690);
out geom;
nwr["amenity"="marketplace"](39.4555,-0.3800,39.4655,-0.3690);
out center tags;"""

# Calles con plazas, en el orden en que se numeran (HUE-001, HUE-002…)
CALLES = [
    "Carrer de Cadis",
    "Carrer de Sueca",
    "Carrer del Literat Azorín",
    "Carrer de Dénia",
    "Carrer de Carles Cervera",
    "Carrer de Pere III el Gran",
    "Carrer del Pintor Salvador Abril",
    "Carrer del Doctor Serrano",
    "Carrer de Sevilla",
    "Carrer dels Tomasos",
    "Carrer de Francesc Sempere",
    "Carrer del Dr Sumsi",
]
CALLE_FISICA = "Carrer de Cadis"  # la plaza del Arduino: la de Cadis más cercana al mercado

N_PLAZAS = 48             # total, contando la física
RADIO_PLAZAS_M = 450      # solo se colocan plazas a esta distancia del mercado (zona compacta)
RADIO_CALLES_M = 800      # calles que se guardan para el plano del mapa
DESPLAZAMIENTO_M = 4.5    # de la línea central de la calle a la fila de coches aparcados
MARGEN_CRUCE_M = 12       # para no poner plazas encima de un cruce
TRAMO_MINIMO_M = 40       # tramos más cortos no reciben plazas


class Proyeccion:
    """Pasa de lat/lon a metros (x hacia el este, y hacia el norte) alrededor de un origen.

    A escala de barrio, una proyección plana basta (error de centímetros).
    """

    def __init__(self, lat0: float, lon0: float) -> None:
        self.lat0, self.lon0 = lat0, lon0
        self.kx = 111_320 * math.cos(math.radians(lat0))
        self.ky = 110_540

    def a_xy(self, lat: float, lon: float) -> tuple[float, float]:
        return (lon - self.lon0) * self.kx, (lat - self.lat0) * self.ky

    def a_latlon(self, x: float, y: float) -> tuple[float, float]:
        return round(self.lat0 + y / self.ky, 6), round(self.lon0 + x / self.kx, 6)


def descargar() -> dict:
    cuerpo = urllib.parse.urlencode({"data": CONSULTA}).encode()
    peticion = urllib.request.Request(OVERPASS, data=cuerpo, headers={"User-Agent": "HUECO-proyecto-educativo/0.1"})
    with urllib.request.urlopen(peticion, timeout=120) as respuesta:
        return json.load(respuesta)


def longitud(puntos: list[tuple[float, float]]) -> float:
    return sum(math.dist(puntos[i], puntos[i + 1]) for i in range(len(puntos) - 1))


def recortar(puntos: list[tuple[float, float]], radio: float) -> list[list[tuple[float, float]]]:
    """Trozos de la polilínea que quedan dentro del círculo de radio dado (centrado en el origen)."""
    trozos, actual = [], []
    for p in puntos:
        if math.hypot(*p) <= radio:
            actual.append(p)
        else:
            if len(actual) >= 2:
                trozos.append(actual)
            actual = []
    if len(actual) >= 2:
        trozos.append(actual)
    return trozos


def punto_a_distancia(puntos: list[tuple[float, float]], d: float) -> tuple[tuple[float, float], tuple[float, float]]:
    """Punto a `d` metros desde el inicio de la polilínea y dirección unitaria en ese punto."""
    for i in range(len(puntos) - 1):
        a, b = puntos[i], puntos[i + 1]
        seg = math.dist(a, b)
        if seg == 0:
            continue
        if d <= seg or i == len(puntos) - 2:
            t = min(d / seg, 1.0)
            direccion = ((b[0] - a[0]) / seg, (b[1] - a[1]) / seg)
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), direccion
        d -= seg
    raise ValueError("polilínea vacía")


def repartir(tramos: list[list[tuple[float, float]]], n: int, lado: int) -> list[tuple[float, float]]:
    """Reparte n plazas a intervalos iguales a lo largo de los tramos de una calle.

    `lado` = +1 (derecha según el sentido del tramo) o -1 (izquierda).
    """
    longitudes = [longitud(t) for t in tramos]
    paso = sum(longitudes) / n
    plazas = []
    for i in range(n):
        d = paso * (i + 0.5)
        for tramo, largo in zip(tramos, longitudes):
            if d <= largo:
                break
            d -= largo
        d = min(max(d, MARGEN_CRUCE_M), largo - MARGEN_CRUCE_M) if largo > 2 * MARGEN_CRUCE_M else largo / 2
        (x, y), (dx, dy) = punto_a_distancia(tramo, d)
        # Perpendicular a la derecha del sentido de avance: (dy, -dx)
        plazas.append((x + lado * DESPLAZAMIENTO_M * dy, y - lado * DESPLAZAMIENTO_M * dx))
    return plazas


def asignar_cupos(largos: dict[str, float], total: int) -> dict[str, int]:
    """Plazas por calle, proporcionales a su longitud (mínimo 2) y sumando exactamente `total`."""
    suma = sum(largos.values())
    cupos = {c: max(2, round(total * largo / suma)) for c, largo in largos.items()}
    por_largo = sorted(largos, key=largos.get, reverse=True)
    i = 0
    while sum(cupos.values()) != total:
        calle = por_largo[i % len(por_largo)]
        if sum(cupos.values()) < total:
            cupos[calle] += 1
        elif cupos[calle] > 2:
            cupos[calle] -= 1
        i += 1
    return cupos


def generar(osm: dict) -> tuple[dict, dict]:
    mercado = next(e for e in osm["elements"] if e.get("tags", {}).get("amenity") == "marketplace")
    centro = mercado.get("center", mercado)
    proy = Proyeccion(centro["lat"], centro["lon"])

    vias: dict[str, list[list[tuple[float, float]]]] = {}
    geojson = {"type": "FeatureCollection", "features": []}
    for e in osm["elements"]:
        if e["type"] != "way" or "geometry" not in e:
            continue
        puntos = [proy.a_xy(p["lat"], p["lon"]) for p in e["geometry"]]
        nombre = e["tags"]["name"]
        vias.setdefault(nombre, []).append(puntos)
        if min(math.hypot(*p) for p in puntos) <= RADIO_CALLES_M:
            geojson["features"].append({
                "type": "Feature",
                "properties": {"nombre": nombre, "tipo": e["tags"].get("highway")},
                "geometry": {"type": "LineString",
                             "coordinates": [[round(p["lon"], 6), round(p["lat"], 6)] for p in e["geometry"]]},
            })

    # Tramos de cada calle elegida dentro de la zona compacta
    tramos = {}
    for calle in CALLES:
        trozos = [t for via in vias.get(calle, []) for t in recortar(via, RADIO_PLAZAS_M)]
        trozos = [t for t in trozos if longitud(t) >= TRAMO_MINIMO_M]
        if not trozos:
            raise SystemExit(f"La calle «{calle}» no tiene tramos útiles dentro de la zona")
        tramos[calle] = trozos

    cupos = asignar_cupos({c: sum(longitud(t) for t in ts) for c, ts in tramos.items()}, N_PLAZAS)
    plazas = []
    for i, calle in enumerate(CALLES):
        lado = 1 if i % 2 == 0 else -1  # alterna la acera entre calles para que no parezca un patrón
        for x, y in repartir(tramos[calle], cupos[calle], lado):
            plazas.append({"calle": calle, "x": x, "y": y})

    # La plaza física: la de su calle más cercana al mercado (así queda en el centro del mapa)
    fisica = min((p for p in plazas if p["calle"] == CALLE_FISICA), key=lambda p: math.hypot(p["x"], p["y"]))
    plazas.remove(fisica)

    salida = []
    lat, lng = proy.a_latlon(fisica["x"], fisica["y"])
    salida.append({"id": "HUE-000", "calle": fisica["calle"], "lat": lat, "lng": lng, "tipo": "fisico"})
    for n, p in enumerate(plazas, start=1):
        lat, lng = proy.a_latlon(p["x"], p["y"])
        salida.append({"id": f"HUE-{n:03d}", "calle": p["calle"], "lat": lat, "lng": lng, "tipo": "simulado"})

    cx = sum(p["lat"] for p in salida) / len(salida)
    cy = sum(p["lng"] for p in salida) / len(salida)
    datos = {
        "barrio": "Russafa, València",
        "fuente": "© OpenStreetMap contributors (ODbL). Plazas colocadas con scripts/generar_plazas.py",
        "generado": date.today().isoformat(),
        "centro": {"lat": round(cx, 6), "lng": round(cy, 6)},
        "zoom": 16,
        "punto_partida": {"nombre": mercado["tags"].get("name", "Mercat de Russafa"),
                          "lat": round(centro["lat"], 6), "lng": round(centro["lon"], 6)},
        "plazas": salida,
    }
    return datos, geojson


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--osm", type=Path, help="JSON de Overpass ya descargado (si no, se descarga)")
    args = parser.parse_args()

    osm = json.loads(args.osm.read_text(encoding="utf-8")) if args.osm else descargar()
    datos, calles = generar(osm)

    destino = RAIZ / "data"
    destino.mkdir(exist_ok=True)
    (destino / "russafa.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (destino / "russafa_calles.geojson").write_text(
        json.dumps(calles, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

    por_calle: dict[str, int] = {}
    for p in datos["plazas"]:
        por_calle[p["calle"]] = por_calle.get(p["calle"], 0) + 1
    print(f"{len(datos['plazas'])} plazas (1 física) en {len(por_calle)} calles · {len(calles['features'])} tramos de calle")
    for calle, n in por_calle.items():
        print(f"  {n:2d}  {calle}")


if __name__ == "__main__":
    main()
