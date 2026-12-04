---
version: 1
slug: "app-templates-mapa-html"
primary_target: "app/templates/mapa.html"
related_targets: []
---

# Mapa público «Encuentra hueco»

- Scope: ruta `/mapa` (plantilla `app/templates/mapa.html`); el mismo mapa se reutiliza en el modo pitch. Visitor mode: **Operate**.
- Audience and job: conductor en Russafa con el móvil, con prisa y luz de día; el jurado en el proyector y en su móvil por QR. Saber en segundos dónde hay plaza libre y llegar.
- Task: ver cuántas libres hay ahora; ir a la libre más cercana (geolocalización o, si no, el Mercat de Russafa) con ruta en Google Maps; ver libres por calle; saber si la plaza física está en directo.
- Content and proof: 48 plazas reales sobre calles de OSM (47 simuladas, siempre etiquetadas); HUE-000 física con el Arduino («EN DIRECTO» solo con handshake OK, si no «VIRTUAL · simulado»); distancia en línea recta, dicha como tal.
- Constraints: marca fijada en PRODUCT.md; sin CDN (vendor) ni teselas de terceros: plano de calles propio en GeoJSON de OSM (CARTO ya pide clave y el día 14 puede no haber Internet); ES/EN; AA; nunca solo color; `prefers-reduced-motion`.
- Memorable moment: «Llévame» sube la fila más cercana del tablero, el mapa vuela a la plaza y una línea discontinua dibuja la distancia; si se ocupa mientras vas, no desaparece: queda tachada con la hora y el tablero ofrece la siguiente.
- Open: URL pública del día 14 (túnel o Wi-Fi del aula) para el QR.
- Review (2026-12-04): revisión final hecha; tres arreglos aplicados y comprobados en móvil y escritorio (aviso del QR sin amarillo, separadores de fila en U, cifras de cada fila que ruedan). Sistema en `DESIGN.md`.

## Direction contract

THESIS: Un panel de llegadas para aparcar: el mapa dice dónde y un tablero en vivo ordena las plazas libres por cercanía, como la pantalla de la parada del bus; cada cambio hace tic en su sitio. Rechaza el clon de Google Maps con chinchetas y buscador flotante, y el dashboard de tarjetas KPI.

OWN-WORLD: Fondo azul marino #0F1B2D y plano de calles propio (OSM) en marinos sobre un suelo más hondo; plazas como puntos: libre = punto verde con halo que late (el punto del logo), ocupada = cuadrado redondeado rojo (la caja del icono), sin dato = cuadrado gris discontinuo. Tarjetas marino elevado con borde fino blanco roto al 10-14 %, esquinas en la proporción del icono. Poppins en titulares, Inter en texto, cifras tabulares en JetBrains Mono que ruedan dígito a dígito. Filas separadas por la línea en U de la plaza. Amarillo vial solo para la plaza física.

STORY: El conductor ve de golpe cuántas plazas hay libres en Russafa y cuál le pilla más cerca; pulsa «Llévame» y obtiene la plaza, la distancia en línea recta y la ruta en Google Maps. Se fía porque la plaza física dice si está en directo o simulada y lo simulado lo pone.

FIRST VIEWPORT: Móvil: mapa a pantalla completa; barra superior compacta (icono + «Encuentra hueco», píldora de estado en vivo, ES/EN; a 390 px no cabe también el logotipo); hoja inferior asomada con la cifra grande de libres (Mono ~56 px), botón primario a todo el ancho «Llévame a la más cercana», la cabecera del tablero y su primera fila (con tres filas la hoja taparía medio mapa: «Mapa incómodo en el móvil»). Escritorio/proyector: columna izquierda de ~400 px con lo mismo más el QR abajo; mapa a la derecha.

FORM: panel de llegadas de la parada (EMT), posición 6 de mi lista ordenada; semilla 00197f22. Traducido a la marca fijada: sin LED ni ámbar; filas con regla fina, cifras Mono y estado por forma + texto.
- Raise (split-flap): debajo es una lista ordenada (una fila = un botón con su etiqueta completa); las columnas no se mueven, solo cambian los dígitos.
- Raise (streaming wall): al enfocar una fila o plaza, el resto del mapa se atenúa.
- Raise (ticket wallet): nada desaparece, se anula: una plaza que se ocupa queda tachada con su hora.
- Raise (acetate manual): una sola capa flotante sobre el mapa a la vez.
- Raise (catalog sleeve): el mapa es dueño del campo; el cromado, mínimo.
- Raise (monochrome marketing): el verde es el único acento; el color solo lleva estado.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
