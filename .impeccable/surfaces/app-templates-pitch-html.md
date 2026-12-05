---
version: 1
slug: "app-templates-pitch-html"
primary_target: "app/templates/pitch.html"
related_targets: ["app/static/css/pitch.css","app/static/js/pitch.js","app/kpis.py"]
---

# Modo pitch (proyector)

- Scope: ruta `/admin/pitch` (plantilla `app/templates/pitch.html`), solo con la sesión del admin; se abre desde la barra del panel. Visitor mode: **Experience** (lo que se enseña es el sistema funcionando; la interfaz se retira). ES/EN con `?lang=`; el día 14 va en inglés.
- Audience and job: jurado y público del IoT Challenge (14 dic 2026) mirando el proyector desde el fondo de la sala; Dani lo maneja desde el portátil con el teclado mientras pone la mano sobre el sensor. Tienen que ver Russafa en directo, creerse que la plaza física es real y que lo estimado está explicado, y abrir el mapa en su móvil.
- Action: ninguna acción principal en pantalla. Teclas (con un dock oculto que hace lo mismo con el ratón): pantalla completa, fórmulas a la vista, QR grande, zoom automático sí/no, foco fijo en HUE-000, reiniciar la cuenta, idioma.
- Content and proof: las 48 plazas por WebSocket (47 simuladas + HUE-000), la placa (EN DIRECTO solo con el handshake), la distancia de HUE-000 como dato, aparcamientos contados desde que empieza la demo, supuestos de `app/kpis.py` (con su fuente; vacíos = `[PENDIENTE: …]`), QR de `/qr/mapa.svg`; el QR grande va sobre el plano en vivo, sin foto (Dani: fotos solo si hacen falta).
- Constraints: sistema de DESIGN.md sin colores nuevos; nada simulado sin su etiqueta; ninguna cifra estimada sin su fórmula; la web no recalcula la ocupación; AA a distancia (letra mínima 18 px en 1920); teclado; `prefers-reduced-motion` sin vuelos ni escalados; sin CDN.
- Memorable moment: Dani tapa el sensor y, sin tocar nada, la cámara vuela a Carrer de Cadis y la plaza real ocupa media pantalla: OCUPADA, 12 cm, por debajo de la raya amarilla de 40 cm.
- Open: URL pública del día 14 para el QR. (Los supuestos de los KPIs se rellenaron el 5 dic con su fuente.)

## Direction contract

THESIS: El modo pitch es un plano de cine: Russafa a pantalla completa y una cámara que vuela sola a HUE-000 cuando el sensor cambia, con el estado de la plaza real en grande al momento. Rechaza el dashboard de proyector (rejilla de tarjetas con KPIs) y la diapositiva estática.

OWN-WORLD: DESIGN.md a escala de sala: plano marino hondo con las calles a su anchura real y marcadores mayores; a la izquierda, el tablero (filas separadas por la U plana, cifras Mono que ruedan); la bahía en U gigante como ficha de la plaza real; verde solo libre, rojo solo ocupada, amarillo solo HUE-000 y su umbral; «Simulado», «Estimado», «VIRTUAL»/«EN DIRECTO» siempre a la vista; `[PENDIENTE: …]` donde falte un supuesto.

STORY: El jurado ve Russafa latiendo (simulada, y se dice), lee cuántas plazas hay libres y lo que se ahorraría, con la fórmula a la vista. Dani pone la mano sobre el sensor y la cámara vuela a Carrer de Cadis: OCUPADA en grande y la distancia por debajo del umbral. La quita y vuelve LIBRE. Al final escanean el QR y abren el mapa en su móvil.

FIRST VIEWPORT: Proyector 1920×1080. Raíl izquierdo de 30 % (máximo 560 px) en marino: logotipo, «Russafa · València» y píldora «En vivo»; tablero de tres filas: plazas libres (Mono 120 px verde, «de 48», «Simulado»), minutos ahorrados y CO₂ evitado («Estimado», fórmula al pasar o con F) y la línea «Contando desde las 18:42 · 37 aparcamientos»; ficha compacta de HUE-000 (anillo amarillo, estado, cm, EN DIRECTO/VIRTUAL); QR abajo. A la derecha, el plano a sangre encuadrado en las 48 plazas. Cuando cambia HUE-000: ficha gigante sobre la mitad derecha del plano (bahía en U de unos 440 px con el punto o el bloque, estado en Poppins 120 px, medidor 0–300 cm con la marca amarilla) y vuelo a zoom 19; el resto de puntos baja al 16 %.

FORM: «Zoom de cine: el plano vuela a HUE-000 cuando cambia», posición 5 de 5 en mi lista ordenada; semilla f706bf5e con 5 candidatas (repartidas 5, 3, 2; manda la 5). Sin ronda de elección: Dani dio luz verde («continúa trabajando»). Code-led: no hay generación de imágenes.
- Gesto propio: el vuelo con la ficha gigante, que aparece en el mismo instante del cambio (el vuelo va detrás, no delante) y se recoge sola a los 8 s sin cambios.
- Movimiento: vuelo de 1,1 s con salida exponencial, la ficha crece desde el lado de la plaza, el estado cambia dentro de la U sin moverla; nada en bucle salvo el halo de lo libre. Con movimiento reducido, encuadre directo y ficha sin escalar.
- Repartidas y no elegidas: 3 «Escenario en tres actos» (portada con QR → en vivo → plaza real) y 2 «Raíl de compases sobre un mismo plano». Del 3 queda el QR grande (sobre el plano en vivo), como un momento aparte (tecla Q), no como acto.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Finish (5 dic 2026)

Revisión hecha en línea, sin subagentes. La dirección salió de la tirada (sin ronda de elección, porque Dani pidió seguir trabajando) y se dijo así.

Detector en una pasada (`impeccable detect --json` sobre pitch.html, pitch.css, pitch.js y las plantillas y hojas tocadas): 102 hallazgos, de los que 26 son del pitch.
- 3 `low-contrast` y 1 color: artefactos de leer la plantilla sin `hueco.css` (texto negro por defecto). En la página real todo el texto es blanco roto o tintas 2 y 3 sobre marino.
- 1 `cramped-padding` en `.qr-rail`: lleva 12 px (8 px en pantallas bajas) con tokens que el análisis estático no resuelve.
- 21 avisos de escala:
  - Tamaños fluidos del proyector, ahora documentados en DESIGN.md (Pitch cifra, Pitch estado, Pitch QR).
  - Radios concéntricos: 16 px por fuera y 10 px en los botones de los controles; 3–5 px en la U plana, el medidor y los puntos, como en el resto del sistema.
- El resto (admin y landing) ya estaba triado en las fases 4 y 5; esta fase no les añade nada nuevo.

Revisión visual a 1920 × 1080, 1440 × 900 y 1280 × 720, con la ficha abierta (tapado y destapado), las fórmulas (F), el QR grande (Q) y la ayuda (?). Una ronda de arreglos y otra de confirmación. Arreglos:
- Los controles se partían en dos filas: el centrado con `left: 50%` dejaba media escena de ancho disponible.
- «HUE-000» y «12 cm» se partían en el raíl y en la ficha a 1440 y 1280.
- El aviso de tecla tapaba la nota de «Demo»: ahora va abajo, encima de los controles.
- A 1280 × 720 el raíl se salía por abajo: se aprieta por debajo de 760 px de alto.
- Hueco muerto en el raíl: la plaza física baja junto al QR (arriba las cifras, abajo «pruébalo tú»).
- Con un teclado en el que «?» llega como «/», la ayuda no se abría.

Accesibilidad:
- Todo se maneja con el teclado (F, Q, Z, R, 0, P, L, M, ?, Escape). Los controles aparecen al tabular.
- Los diálogos meten el foco dentro y lo devuelven al cerrar.
- Cada cambio de HUE-000 se anuncia con `aria-live`.
- Las fórmulas son `role="tooltip"` con `aria-describedby` en su fila.
- Los puntos del plano van ocultos para el lector de pantalla, porque el tablero dice lo mismo en texto.
- Con movimiento reducido el encuadre es directo, sin escalar.

Rásteres: ninguno nuevo. Las fotos de Pexels que se procesaron para el QR grande se retiraron antes de publicar (no hacían falta). La procedencia de la foto de la landing ya incluye a su autor, Djimmer Koster.

Veredicto: se publica como fase 6. Sin probar con la placa física (el miércoles 9).
Supuestos de los KPIs, rellenos el 5 dic con su fuente comprobada en el original (detalle en `app/kpis.py`):
- minutos por vuelta: 3,57 min (media europea, hEART 2025);
- km por vuelta: 0,8 km (Shoup, ACCESS 2007);
- g de CO₂ por km: 157 g/km (MITECO, turismo diésel 2025).

Comprobado a 1440×900 con F: las dos fórmulas con sus cifras y sus fuentes caben sin taparse.

Queda la URL pública del día 14 (`URL_PUBLICA` o `run.py --lan`).
