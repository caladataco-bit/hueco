"""Panel de administración: sesión, API, alertas, simulador, Arduino (placa virtual), leads y CSV."""
from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

CLAVE = "clave-de-prueba-123"  # contraseña SOLO para los tests (en la web real la pone run.py)


@pytest.fixture()
def con_clave(entorno, monkeypatch):
    from app.config import obtener_ajustes
    from app.seguridad import hash_password

    monkeypatch.setenv("ADMIN_PASSWORD_HASH", hash_password(CLAVE))
    obtener_ajustes.cache_clear()


@pytest.fixture()
def web(con_clave):
    """La web con contraseña configurada, sin haber entrado."""
    from app.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture()
def admin(web):
    """La web con la sesión del admin ya iniciada."""
    r = web.post("/admin/entrar", data={"password": CLAVE}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/admin"
    return web


def estado(cliente):
    return cliente.app.state


def plaza(cliente, sensor_id):
    return next((p for p in cliente.get("/api/plazas").json() if p["id"] == sensor_id), None)


def una_simulada(cliente):
    return next(p for p in cliente.get("/api/plazas").json() if p["tipo"] == "simulado")


# ---------- Sesión ----------
def test_entrar_y_salir(web):
    r = web.get("/admin", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/admin/entrar"
    assert 'type="password"' in web.get("/admin/entrar").text

    r = web.post("/admin/entrar", data={"password": "otra-cosa"})
    assert r.status_code == 401 and "Contraseña incorrecta" in r.text

    r = web.post("/admin/entrar", data={"password": CLAVE}, follow_redirects=False)
    assert r.status_code == 303
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    pagina = web.get("/admin")
    assert pagina.status_code == 200 and pagina.headers["cache-control"] == "no-store"
    assert pagina.headers["x-frame-options"] == "DENY"

    web.post("/admin/salir")
    assert web.get("/admin", follow_redirects=False).status_code == 303


def test_sin_contrasena_configurada_no_se_puede_entrar(entorno, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", "")
    from app.config import obtener_ajustes
    from app.main import app

    obtener_ajustes.cache_clear()
    with TestClient(app) as c:
        assert "run.py password" in c.get("/admin/entrar").text
        assert c.post("/admin/entrar", data={"password": ""}).status_code == 503


def test_tras_cinco_fallos_hay_que_esperar(web):
    for _ in range(5):
        assert web.post("/admin/entrar", data={"password": "mal"}).status_code == 401
    r = web.post("/admin/entrar", data={"password": CLAVE})  # ni siquiera con la buena
    assert r.status_code == 429 and "Espera" in r.text


def test_el_panel_trae_sus_seis_pestanas(admin):
    html = admin.get("/admin").text
    for pestana in ("resumen", "arduino", "plazas", "simulador", "alertas", "leads"):
        assert f'id="tab-{pestana}"' in html and f'id="panel-{pestana}"' in html
    assert 'id="config-admin"' in html
    # El verde es solo para «libre» (DESIGN.md): las acciones del panel no usan el botón verde
    assert "boton--primario" not in html and "boton--primario" not in admin.get("/admin/entrar").text


def test_lo_simulado_del_resumen_va_marcado(admin):
    """La ocupación de ahora y los sensores con señal cuentan plazas simuladas: llevan la etiqueta."""
    html = admin.get("/admin").text
    assert html.count('x-show="resumenSimulado">Simulado<') == 2
    assert 'x-text="textoComposicion"' in html


def test_los_estaticos_se_revalidan(web):
    """Tras actualizar la web, el navegador no se queda con un CSS o JS viejo."""
    r = web.get("/static/js/admin.js")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-cache"
    r = web.get("/static/js/admin.js", headers={"If-None-Match": r.headers["etag"]})
    assert r.status_code == 304


def test_la_api_del_admin_exige_sesion(web):
    assert web.get("/admin/api/estadisticas").status_code == 401
    assert web.post("/admin/api/simulador", json={"activo": False}).status_code == 401
    assert web.get("/admin/exportar/leads.csv").status_code == 401
    assert web.post("/admin/api/placa/comando", json={"comando": "0"}).status_code == 401


def test_una_web_ajena_no_puede_cambiar_nada(admin):
    r = admin.post("/admin/api/simulador", json={"activo": False}, headers={"Origin": "https://otra-web.example"})
    assert r.status_code == 403
    assert admin.post("/admin/api/simulador", json={"activo": False},
                      headers={"Origin": "http://testserver"}).status_code == 200


def test_websocket_del_admin(web):
    with web.websocket_connect("/ws/admin") as ws, pytest.raises(WebSocketDisconnect) as cierre:
        ws.receive_json()
    assert cierre.value.code == 4401  # sin sesión: el panel vuelve a la página de entrar

    web.post("/admin/entrar", data={"password": CLAVE})
    with web.websocket_connect("/ws/admin") as ws:
        foto = ws.receive_json()
        extra = ws.receive_json()
    assert foto["tipo"] == "snapshot" and len(foto["datos"]["plazas"]) == 48
    assert extra["tipo"] == "admin"
    assert {"conexion", "notas", "simulador", "alertas", "leads"} <= set(extra["datos"])


# ---------- Resumen ----------
def test_estadisticas(admin):
    datos = admin.get("/admin/api/estadisticas").json()
    assert datos["ahora"]["total"] == 48
    assert datos["sensores"]["activos"] == 48
    h = datos["historial"]
    # En los tests el historial es de 2 días: tocan 2 o 3 fechas (no 7 filas vacías)
    assert 2 <= len(h["calor"]) <= 3 and all(len(f["valores"]) == 24 for f in h["calor"])
    assert any(v is not None for v in h["calor"][0]["valores"])
    assert h["plazas"] == 47  # solo las simuladas: la física va aparte, con sus datos reales
    assert 0 < h["ocupacion_media"] < 1 and h["rotacion"] > 0 and h["duracion_media_min"] > 0
    assert datos["fisico"]["id"] == "HUE-000" and datos["fisico"]["cambios"] == 0  # sin Arduino, nada real


def test_resumir_cuenta_bien_un_caso_sencillo():
    from zoneinfo import ZoneInfo

    from app.estadisticas import resumir

    t0 = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)  # 10:00 en Valencia
    eventos = {"HUE-001": [(t0 + timedelta(minutes=30), True), (t0 + timedelta(minutes=90), False)]}
    r = resumir(eventos, {"HUE-001": False}, t0, t0 + timedelta(hours=2), ZoneInfo("Europe/Madrid"))
    fila = r["calor"][-1]["valores"]
    assert fila[10] == 0.5 and fila[11] == 0.5   # media hora ocupada de cada hora
    assert r["llegadas"] == 1 and r["duracion_media_min"] == 60.0
    assert r["ocupacion_media"] == 0.5 and r["rotacion"] == 12.0  # 1 llegada en 2 h = 12 al día


# ---------- Sensores ----------
def test_alta_edicion_baja_y_vuelta_de_un_sensor(admin):
    siguiente = admin.get("/admin/api/sensores").json()["siguiente_id"]
    assert siguiente == "HUE-048"
    r = admin.post("/admin/api/sensores", json={"calle": "Carrer de Cadis", "lat": 39.4615, "lng": -0.3718})
    assert r.status_code == 201 and r.json()["id"] == "HUE-048"
    nueva = plaza(admin, "HUE-048")
    assert nueva["tipo"] == "simulado" and nueva["ocupada"] in (True, False)  # el simulador ya la mueve

    assert admin.patch("/admin/api/sensores/HUE-048", json={"calle": "Carrer de Sueca"}).status_code == 200
    assert plaza(admin, "HUE-048")["calle"] == "Carrer de Sueca"

    assert admin.patch("/admin/api/sensores/HUE-048", json={"estado": "baja"}).status_code == 200
    assert plaza(admin, "HUE-048") is None
    assert [s["id"] for s in admin.get("/admin/api/sensores").json()["bajas"]] == ["HUE-048"]

    assert admin.patch("/admin/api/sensores/HUE-048", json={"estado": "activo"}).status_code == 200
    assert plaza(admin, "HUE-048")["estado"] == "activo"


def test_alta_de_sensor_con_errores(admin):
    lejos = admin.post("/admin/api/sensores", json={"calle": "Gran Via", "lat": 40.4168, "lng": -3.7038})
    assert lejos.status_code == 422 and "lejos de Russafa" in lejos.json()["detail"]
    repetido = admin.post("/admin/api/sensores", json={"id": "HUE-001", "calle": "Carrer de Cadis",
                                                       "lat": 39.4615, "lng": -0.3718})
    assert repetido.status_code == 409
    fisico = admin.patch("/admin/api/sensores/HUE-000", json={"estado": "baja"})
    assert fisico.status_code == 409 and "Arduino" in fisico.json()["detail"]


def test_forzar_a_mano_solo_las_simuladas(admin):
    p = una_simulada(admin)
    r = admin.post(f"/admin/api/sensores/{p['id']}/forzar", json={"ocupada": not p["ocupada"]})
    assert r.status_code == 200
    ahora_p = plaza(admin, p["id"])
    assert ahora_p["ocupada"] is (not p["ocupada"]) and ahora_p["origen"] == "manual"
    assert admin.post("/admin/api/sensores/HUE-000/forzar", json={"ocupada": True}).status_code == 409
    al_azar = admin.post("/admin/api/simulador/azar", json={"ocupada": False})
    assert al_azar.status_code == 200 and al_azar.json()["ocupada"] is False


# ---------- Simulador y reset ----------
def test_controles_del_simulador(admin):
    info = admin.post("/admin/api/simulador", json={"activo": False, "velocidad": 60, "hora_punta": True}).json()
    assert info["activo"] is False and info["velocidad"] == 60 and info["hora_punta"] is True
    assert info["demanda"] == 0.95
    assert admin.post("/admin/api/simulador", json={"velocidad": 1000}).status_code == 422


def test_reset_demo(admin):
    p = una_simulada(admin)
    admin.post("/admin/api/simulador", json={"velocidad": 200, "hora_punta": True})
    admin.post(f"/admin/api/sensores/{p['id']}/fallo", json={"fallo": True})
    r = admin.post("/admin/api/demo/reset")
    assert r.status_code == 200 and r.json()["eventos"] > 0
    info = estado(admin).sim.info()
    assert info["velocidad"] == 15 and info["hora_punta"] is False and info["sin_senal"] == []
    assert len(admin.get("/api/plazas").json()) == 48


# ---------- Alertas ----------
def test_un_sensor_mudo_abre_una_alerta_y_al_volver_se_cierra(admin):
    p = una_simulada(admin)
    st = estado(admin)
    assert admin.post(f"/admin/api/sensores/{p['id']}/fallo", json={"fallo": True}).status_code == 200

    def callar():
        from app.reloj import ahora

        st.estado.plazas[p["id"]].ultimo_ping = ahora() - timedelta(minutes=10)
        return st.alertas.revisar()

    assert admin.portal.call(callar) is True
    abiertas = admin.get("/admin/api/alertas").json()["abiertas"]
    assert [a["sensor_id"] for a in abiertas] == [p["id"]]
    assert plaza(admin, p["id"])["ocupada"] is None  # si no habla, no se sabe: sin dato

    assert admin.post(f"/admin/api/sensores/{p['id']}/fallo", json={"fallo": False}).status_code == 200
    info = admin.get("/admin/api/alertas").json()
    assert info["abiertas"] == [] and info["recientes"][0]["sensor_id"] == p["id"]
    assert plaza(admin, p["id"])["ocupada"] in (True, False)


def test_al_despertar_el_portatil_no_saltan_alertas_falsas(admin):
    """Con el portátil dormido nadie pudo dar señal: al volver no se acusa a ningún sensor, pero si
    después siguen callados más de X minutos, entonces sí."""
    st = estado(admin)

    def dormir_y_despertar():
        from app.reloj import ahora

        despierta = ahora() + timedelta(minutes=30)  # media hora con la tapa cerrada
        st.alertas.tras_pausa(despierta)
        al_volver = st.alertas.revisar(despierta)
        luego = st.alertas.revisar(despierta + timedelta(minutes=st.alertas.minutos + 1))
        return al_volver, luego

    al_volver, luego = admin.portal.call(dormir_y_despertar)
    assert al_volver is False
    assert luego is True  # el margen no apaga las alertas: nadie habló en X minutos


def test_minutos_de_las_alertas(admin):
    assert admin.put("/admin/api/alertas/ajuste", json={"minutos": 2}).json()["minutos"] == 2
    assert admin.get("/admin/api/alertas").json()["minutos"] == 2
    assert admin.put("/admin/api/alertas/ajuste", json={"minutos": 0}).status_code == 422


# ---------- Arduino (placa virtual) ----------
def test_comandos_a_la_placa(admin):
    for _ in range(50):
        if admin.get("/api/placa").json()["conexion"] == "virtual":
            break
        time.sleep(0.1)
    saludo = admin.post("/admin/api/placa/comando", json={"comando": "0"}).json()
    assert saludo["ok"] and saludo["linea"] == "ACK;BOARD=HUECO"
    ocupada = admin.post("/admin/api/placa/comando", json={"comando": "2"}).json()
    assert ocupada["linea"] in ("OCUPADA:0", "OCUPADA:1")
    raro = admin.post("/admin/api/placa/comando", json={"comando": "x"}).json()
    assert raro["linea"] == "ERR Unknown" and "no reconoce" in raro["descripcion"]
    tilde = admin.post("/admin/api/placa/comando", json={"comando": "ñ"})
    assert tilde.status_code == 422 and "un solo carácter" in tilde.json()["detail"]
    assert admin.post("/admin/api/placa/comando", json={"comando": "01"}).status_code == 422


# ---------- Leads y CSV ----------
def test_leads_a_mano_estado_notas_y_csv(admin):
    nuevo = {"ayuntamiento": "=HYPERLINK(\"http://x\")", "nombre": "Prueba", "email": "prueba@example.com",
             "plazas_estimadas": 120}
    r = admin.post("/admin/api/leads", json=nuevo)
    assert r.status_code == 201
    lead_id = r.json()["id"]
    cambio = admin.patch(f"/admin/api/leads/{lead_id}", json={"estado": "contactado", "notas": "Llamar el lunes"})
    assert cambio.json()["estado"] == "contactado" and cambio.json()["notas"] == "Llamar el lunes"
    assert admin.patch(f"/admin/api/leads/{lead_id}", json={"estado": "ganado"}).status_code == 422

    csv = admin.get("/admin/exportar/leads.csv")
    assert csv.headers["content-type"].startswith("text/csv")
    assert csv.text.startswith("﻿id;fecha;ayuntamiento")
    assert "'=HYPERLINK" in csv.text  # Excel no lo ejecutará como fórmula

    assert admin.post("/admin/api/leads", json={**nuevo, "email": "sin-arroba"}).status_code == 422
    assert admin.delete(f"/admin/api/leads/{lead_id}").status_code == 204
    assert admin.get("/admin/api/leads").json() == []


def test_exportar_eventos(admin):
    todo = admin.get("/admin/exportar/eventos.csv?dias=1").text.splitlines()
    assert todo[0] == "﻿fecha_hora;sensor;calle;estado;origen;dato_real;distancia_cm"
    assert len(todo) > 10 and "no (simulado)" in todo[1]
    reales = admin.get("/admin/exportar/eventos.csv?origen=arduino").text.splitlines()
    assert len(reales) == 1  # sin Arduino no hay ni un dato real: solo la cabecera
