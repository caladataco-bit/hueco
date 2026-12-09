# HUECO — contexto del proyecto

> Lee esto antes de tocar nada. Dani (el usuario) escribe en español: responde en español.

## Qué es HUECO
Proyecto de 1º de IGE en EDEM (IoT Challenge) de Dani, Pablo Jordán, Nicolás Broseta y Antonio Sánchez.
Presentación final: **14 de diciembre de 2026** (el pitch es en inglés).

- Sensor IoT de bajo coste para plazas de aparcamiento en la calle: detecta si la plaza está libre u
  ocupada y avisa en tiempo real a los conductores para que no den vueltas buscando sitio.
- Prototipo: Arduino Uno (es un clon: el puerto puede no llamarse «Arduino»), sensor ultrasónico
  HC-SR04 y LED verde/rojo, en el suelo dentro de una carcasa tipo bache plano impresa en 3D.
  Idea: alimentarlo con placa solar.
- Negocio: se vende a ayuntamientos, empezando por Valencia. Sin cámaras ni obras.
  ODS 11 (ciudades sostenibles) y 13 (acción climática).
- Esta web: landing para ayuntamientos, mapa público en vivo («Encuentra hueco», barrio de
  **Russafa**), panel de administración y modo pitch para el proyector.

## Reglas
1. `arduino/hueco/hueco.ino` es una entrega de clase: **no se modifica** salvo que Dani lo pida.
2. **La ocupación la decide el Arduino.** La web usa `OCUPADA` y muestra `DIST_CM` solo como dato.
   Nunca recalcula libre/ocupada a partir de la distancia.
3. Pines y umbral salen de la configuración (`.env` → `app/config.py`); no se escriben a fuego en la web.
4. La web nunca se rompe por falta de placa: sin Arduino entra la placa virtual, siempre
   etiquetada como «VIRTUAL» / «simulado».
5. Datos honestos: lo simulado se marca como simulado; los KPIs estimados enseñan su fórmula; la
   plaza física solo dice «EN DIRECTO» con el handshake OK. No inventar cifras de mercado:
   usar `[PENDIENTE: …]`. Las cifras del problema de la landing son una estimación propia del equipo
   (150.000 vehículos al día) y la página lo dice; sus km y g de CO₂ por km son los de `app/kpis.py`
   (si cambian, `tests/test_landing.py` avisa).
6. Secretos solo en `.env` (contraseña del admin hasheada con scrypt). Nunca en el código ni en git.
7. Código limpio, comentarios en español, sin dependencias innecesarias. Librerías JS y fuentes
   copiadas en `app/static/vendor/` (sin CDN: tiene que funcionar el día de la presentación).
8. Trabajo por fases: comprobar que arranca, commit al cerrar cada fase y resumen de 2-3 líneas
   (qué funciona y cómo probarlo). Lo que no se pueda probar (la placa física) se dice claramente,
   con pasos exactos para que Dani lo pruebe.

## Protocolo serie (fuente de verdad: el sketch)
9600 baudios. Comandos de **un carácter, sin salto de línea**. El Arduino no envía nada por su
cuenta: solo contesta cuando le preguntas.

| Envío | Respuesta |
|---|---|
| `0` | `ACK;BOARD=HUECO` (saludo / handshake) |
| `1` | `DIST_CM:<cm>` (entero; `0` = sin eco) |
| `2` | `OCUPADA:<0 o 1>` (1 = hay coche) |
| `\n` o `\r` | nada (el sketch los ignora) |
| cualquier otro | `ERR Unknown` |

- Contesta en menos de 0,2 s: el sketch lee un carácter por vuelta de `loop()` (~110-150 ms).
  Hay que **esperar la respuesta antes de mandar el siguiente comando**; nunca dos seguidos.
- Al abrir el puerto, el Uno se reinicia: esperar ~2 s, vaciar el buffer y mandar `0`.
  Solo es una placa HUECO si contesta `ACK;BOARD=HUECO`.
- Lógica del sketch (para entenderla; la web no la replica): lectura válida si `0 < d < 300`;
  ocupada si `d < 40`; sin eco, sigue ocupada si la última lectura válida era `< 15` cm.
- Pines del montaje: TRIG 8, ECHO 9, LED verde 6, LED rojo 4.

## Arquitectura
- **Backend:** FastAPI + SQLModel (SQLite en `data/hueco.db`) + pyserial. Python ≥ 3.11 (probado con 3.15).
- **Tiempo real:** WebSocket `/ws` (canal público) y `/ws/admin` (log serie, distancia, alertas).
- **Frontend:** plantillas Jinja + Alpine.js + Leaflet, sin Node ni compilación. Las gráficas son
  SVG/CSS propios (sin Chart.js: el encargo decía «Chart.js o similar» y así no hay nada que descargar).
- `app/estado.py` es el único sitio que cambia el estado de una plaza: guarda el `Evento`,
  actualiza el `Sensor` y avisa por WebSocket. Lo usan el simulador, la conexión serie y el admin.
- `app/arduino/`: `protocolo.py` (parser puro), `puertos.py` (candidatos USB, apertura exclusiva,
  errores explicados), `canal.py` (un comando cada vez, descarta respuestas tardías), `conexion.py`
  (un hilo es el único dueño del puerto: detección probando `0` tras 2 s de reinicio, polling
  `2`→`1` cada 500 ms, comandos manuales entre vueltas, reconexión solo si se desenchufa; sin
  respuesta 5 s → plaza «sin dato»), `placa_virtual.py` (puerto falso que imita el sketch),
  `servicio.py` (puente hilo → bucle asyncio) y `diagnostico.py` (`run.py placa`).
- `PLACA_MODO`: `auto` (real si está, si no virtual), `real`, `virtual` (tests: nunca toca puertos).
  Origen de los eventos de HUE-000: `arduino` (handshake OK) o `virtual`.
- Frontend: `app/templates/base.html` (común), `landing.html`, `mapa.html`, `admin.html`,
  `admin_entrar.html` y `pitch.html`; `app/static/css/hueco.css` (tokens y componentes comunes, también
  botones, campos `.campo`, controles `.segmentos`, `.etiqueta-sim` y `mark.pendiente`: **seguir
  `DESIGN.md`** en admin, landing y pitch), `plano.css` (el plano de Leaflet, común, con la lente
  `.pm--apagada`), `landing.css`, `mapa.css`, `admin.css` y `pitch.css`;
  `app/static/js/tiempo-real.js` (WebSocket con reconexión), `comun.js` (cifras que ruedan, también
  «1.234» y «12,4», marcadores y plano, comunes), `landing.js` (componente `landing`), `mapa.js`
  (componente `mapa`), `admin.js` (componente `admin`) y `pitch.js` (componente `pitch`).
- Landing (`/`, `rutas/publico.py`): expediente con portada, índice y 7 apartados. El formulario hace
  `POST /piloto` (JSON con JS → 201/422/429/403; sin JS → 303 a `/?piloto=gracias|error#piloto`).
  Pasa por `leads.validar_solicitud` (las mismas reglas que `landing.js`), la trampa para robots
  (campo oculto `web`) y `app.state.freno_piloto` (`leads.FrenoEnvios`: 10 cada 10 min por IP, 100 por
  hora; solo cuentan los aceptados). Avisa al panel con `leads` y `lead_nuevo`. Las plazas de la foto
  (`PLAZAS_FOTO`, en % de la foto) son de ejemplo; la foto y su procedencia están en `app/static/img/`.
- `app/plantillas.py`: filtro Jinja `pendientes` que escapa el texto y envuelve cada `[PENDIENTE: …]` o
  `[FOTO: …]` en `<mark class="pendiente">` (usarlo en todo texto de i18n que pueda llevarlos), y filtro
  `numero(lang)` («1,5» / «1.5»).
- Modo pitch (`/admin/pitch`, solo con sesión; el panel lo abre con `?lang=en`): raíl con el tablero
  (libres, minutos y CO₂ estimados), la plaza física y el QR; plano a sangre. Al cambiar HUE-000 sale
  la ficha grande y el plano vuela (8 s y se recoge; R la fija). Teclas F, Q, Z, R, 0, P, L, M y ?.
  `app/kpis.py`: supuestos con fuente (3,57 min, 0,8 km y 157 g de CO₂/km, comprobados en los
  originales; `None` = `[PENDIENTE: …]`, nunca una cifra inventada) y la
  cuenta de aparcamientos de la demo (eventos `ocupada` que no son `historico`, desde `desde`);
  los usan el pitch (`GET /admin/api/pitch?desde=`) y la fórmula del CO₂ de la landing (las cifras del problema usan los mismos km y g/km).
  Mano virtual para ensayar sin placa: `POST /admin/api/placa/virtual` (`distancia_cm` o `null` =
  coches automáticos; 409 con el Arduino de verdad), en la pestaña Arduino y con la tecla M.
- Admin (`/admin`): `sesion.py` (hash scrypt en `.env`, cookie firmada de 12 h, SameSite strict,
  freno de intentos, mismo origen), `rutas/admin.py` (páginas) y `rutas/admin_api.py` (API; las
  rutas que tocan el estado son `async` para correr en el bucle), `alertas.py` (sensores sin señal más
  de X min), `estadisticas.py` (mapa de calor, rotación, tiempo medio: del historial sintético),
  `leads.py`, `exportar.py` (CSV para Excel: «;», BOM, celdas protegidas), `panel.py` (fotos del
  estado y reset demo) y `tareas.py` (latidos cada 30 s y revisión de alertas cada 10 s).
  Cada pestaña del panel cambia la «lente» del plano (DESIGN.md, *The Lens Rule*).
- `app/i18n.py`: textos ES/EN (`comun`, `mapa`, `js`, `landing`, `landing_js`). Un test compara la
  forma entera de los dos idiomas: claves, listas, huecos `{x}` y marcas `[PENDIENTE: …]`.
  Idioma: `?lang=` → cookie `hueco_idioma` → `Accept-Language` → español.
- Marca en `assets/brand/` (servida en `/marca`): PNG originales del equipo (no tocar: llevan
  credenciales de contenido C2PA) y redibujo en SVG. QR del mapa en `/qr/mapa.svg` (segno):
  `URL_PUBLICA` → host de la visita si no es local → `URL_LAN` (la pone `run.py --lan`) → local.
- `PRODUCT.md` (usuarios, principios) y `DESIGN.md` + `.impeccable/` (sistema visual, briefs del mapa,
  del panel y de la landing, capturas de revisión sin versionar): los usa la skill de diseño *impeccable*.
- `app/simulador.py`: plazas simuladas (demanda por hora, velocidad, hora punta) e historial
  sintético de 14 días (eventos con origen `historico`).
- `data/russafa.json`: plazas sobre calles reales, generadas con `scripts/generar_plazas.py` a
  partir de OpenStreetMap (© OpenStreetMap contributors, ODbL).

## Comandos
- Arrancar: `python3 run.py` (Windows: `py run.py`) → http://127.0.0.1:8000.
  La primera vez crea `.venv`, instala dependencias, genera `.env` (pide la contraseña del admin) y la BD.
- Tests: `python3 run.py test`
- Probar la placa (con la web cerrada): `python3 run.py placa [puerto] [--vigilar]`
- Cambiar la contraseña del admin: `python3 run.py password`
- Para abrirlo desde móviles de la misma Wi-Fi: `python3 run.py --lan`
- Servidor de desarrollo sin tocar los datos de Dani:
  `DB_RUTA=/tmp/hueco_dev.db .venv/bin/python -m uvicorn app.main:app --port 8010 --reload`

## Notas técnicas (versiones de 2026)
- SQLModel 0.0.50 guarda los `datetime` **con zona** (en UTC). Usar siempre `reloj.ahora()`
  (hora de Valencia con zona) y `reloj.local()` para agrupar por hora o día; nunca fechas sin zona.
- Starlette 1.x: `plantillas.TemplateResponse(request, "pagina.html", {...})` (la request va primero).
- Tests con `httpx2` (Starlette ya no quiere `httpx`). Para tocar el estado desde un test, pasar
  por el bucle del servidor: `cliente.portal.call(funcion, ...)`.
- Versiones fijadas en `requirements.txt` (probadas con Python 3.15).
- Mapa: CARTO y otros proveedores de teselas ya piden clave → plano propio (`/api/calles`, GeoJSON de
  OSM) dibujado con Leaflet a anchura real de calle; nombres de calle colocados sin solaparse.
- Alpine 3: los `$refs` no existen aún en `init()` (usar `$nextTick`); `x-show` enseña el elemento en
  el siguiente frame, así que para medir o encuadrar usar `despues()` (`$nextTick` + doble
  `requestAnimationFrame`); `:class` con arrays mete los valores falsos: devolver cadenas.
  `:style` en cadena pisa el `display: none` de `x-show`: usar la forma de objeto. Un `x-model`
  sobre un objeto que puede ser `null` va dentro de `<template x-if>`.
- Estáticos con `Cache-Control: no-cache` (clase `Estaticos` en `main.py`): el navegador revalida y
  nunca se queda con un CSS o JS viejo tras actualizar.
- En el panel, el dock y el raíl llevan `position: relative`: si no, los textos `.solo-lectores`
  (absolutos) se escapan del contenedor con scroll y alargan la página.
- Portátil dormido: al despertar, todos los sensores parecían mudos a la vez y saltaban alertas
  falsas. `tareas.vigilar_alertas` detecta la pausa (más de 1 min entre revisiones) y
  `VigilanteAlertas.tras_pausa()` cuenta el silencio desde la vuelta; las alertas que ya estaban
  abiertas siguen abiertas. Con `--reload`, tocar un `.py` reinicia el servidor y el simulador.
- Geolocalización solo en contexto seguro (HTTPS o localhost): por la Wi-Fi en `http://` el mapa sale
  del Mercat de Russafa y lo explica.
- Capturas con el navegador integrado: con el panel oculto la página va en segundo plano y las
  transiciones CSS se congelan a medias (capturas engañosas). Enseñar el panel antes de capturar.
- Tests de la conexión sin hardware: `PlacaVirtual` haciéndose pasar por un puerto USB y, en
  Mac/Linux, un pseudoterminal (`os.openpty`) con un Arduino de mentira (pyserial de verdad).
- Navegar de `/` a `/#algo` no recarga la página (solo salta al ancla): para ver un CSS o JS
  cambiado, recargar de verdad.
- SVG con `pathLength="100"`: `stroke-dasharray` también se mide en esa escala (un «26 30» son
  dos trazos). Para trazos finos, quitar `pathLength`; para dibujar una línea, `dasharray 100` y
  `dashoffset` de 100 a 0.
- En la landing, el foco tras un `x-show` va con `despues()` (como en el mapa): con `$nextTick` el
  elemento aún está oculto y el foco se pierde.
- Para centrar algo absoluto de ancho automático, nada de `left: 50%` + `translate`: el ancho disponible
  pasa a ser la mitad y el contenido se parte. Usar `left` y `right` con `width: fit-content` y
  `margin-inline: auto` (los controles y avisos del modo pitch).
- La ficha grande del pitch escala el estado con el ancho de la ficha (`container-type: inline-size` y
  unidades `cqi`): «OCUPADA» o «SIN DATO» caben siempre.

## Estado
- [x] Repo, `CLAUDE.md` y sketch
- [x] Fase 1: backend + simulador + BD
- [x] Fase 2: conexión serie real + tests del parser
- [x] Fase 3: marca + mapa público «Encuentra hueco»
- [x] Fase 4: admin (login, resumen, plazas, Arduino en directo, simulador, alertas, leads, CSV)
- [x] Fase 5: landing (expediente, formulario de piloto → leads, ES/EN)
- [x] Fase 6: modo pitch y pulido (sin probar aún con la placa física: README, apartado 3.7)

## Pendiente de Dani
Marcados en la web como `[PENDIENTE: …]` o `[FOTO: …]` (textos en `app/i18n.py`):
- Foto o render de la carcasa.
- Fotos y roles del equipo.
- Saber explicar en el pitch de dónde sale la estimación de 150.000 vehículos al día.
- Revisar los supuestos de los KPIs (ya con valor y fuente: `app/kpis.py` y README, «Cifras
  honestas») y saber defenderlos en el pitch; cambiarlos ahí si el equipo prefiere otros.
- Probar el modo pitch con la placa física (README, apartado 3.7) y la URL pública del día 14.
- Comprobar en Pexels que el fotógrafo se escribe «Djimmer Koster» (sale del nombre del archivo descargado).

Decidido por el equipo el 9-dic-2026 (en `app/i18n.py`, español e inglés): precio (150 € por plaza y
3 € al mes), piloto tipo (50 plazas, 12 meses, 9.300 € sin IVA, contrato menor), NB-IoT en el
producto final, «Dani Talayero» y las cifras del problema (≈ 0,8 km por búsqueda y ≈ 19 t de CO₂
al día).
