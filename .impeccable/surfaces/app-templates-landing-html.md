---
version: 1
slug: "app-templates-landing-html"
primary_target: "app/templates/landing.html"
related_targets: ["app/static/css/landing.css","app/static/js/landing.js","app/rutas/publico.py"]
---

# Landing para ayuntamientos

- Scope: ruta `/` (plantilla `app/templates/landing.html`), sustituye a la página provisional. Visitor mode: **Persuade**. El modo pitch (fase 6) será otra superficie.
- Audience and job: técnicos y responsables de movilidad de ayuntamientos (empezando por València) y el jurado del IoT Challenge (14 dic 2026, pitch en inglés). Entender de un vistazo qué es HUECO, creérselo (prototipo funcionando, datos en vivo, honestidad) y pedir un piloto.
- Action: «Solicita un piloto en tu ciudad»: formulario que guarda el lead en la base de datos y avisa al panel al momento.
- Content and proof: prototipo real (Arduino Uno + HC-SR04 + LED; protocolo `2` → `OCUPADA:1`), umbral de la configuración, Russafa en directo (47 simuladas + HUE-000, etiquetado), foto aérea de Pexels (franja del pasillo con un coche dando vueltas). Cifras del problema: estimación propia del equipo (150.000 vehículos al día), marcada como tal, con los km y el CO₂ por km de `app/kpis.py`. Precio, piloto tipo y NB-IoT, decididos por el equipo. Siguen como `[PENDIENTE: …]` los roles y fotos del equipo y las vueltas evitadas; la carcasa, como `[FOTO: …]`.
- Constraints: sistema de DESIGN.md sin colores nuevos (verde solo libre; la acción principal de aquí no lleva a una plaza libre → blanco roto); ES/EN con las mismas claves; sin CDN; AA, teclado, nunca solo color, `prefers-reduced-motion`; sin JS el contenido se ve y el formulario se envía igual.
- Memorable moment: en la portada, en una fila de plazas todas ocupadas, un coche sale, el sensor hace ping y la plaza vacía se queda con el punto verde latiendo: el icono de HUECO.
- Open: fotos y roles del equipo, render de la carcasa, cifras del problema con fuente, precio por plaza (todo lo pone Dani).

## Direction contract

THESIS: La landing es un expediente técnico para el ayuntamiento: portada, índice y siete apartados numerados que se leen como una propuesta de piloto, con el prototipo funcionando dentro. Rechaza la landing SaaS de plantilla (héroe + tres tarjetas con icono + logos + testimonios) y la web municipal antigua.

OWN-WORLD: El de DESIGN.md: marinos en capas, bordes finos de blanco roto, la U de la plaza como separador y como ilustración; Poppins en títulos, Inter en texto, Mono solo para cifras, números de apartado y protocolo; verde solo libre, rojo solo ocupada, amarillo solo el umbral; `[PENDIENTE: …]` como marca discontinua bien visible.

STORY: El técnico ve el problema (un coche dando vueltas con plazas libres al lado), entiende el mecanismo en tres pasos (sensor → servidor → móvil), revisa la ficha técnica y la comparación con cámaras y obras, comprueba que no se inventa nada (fórmulas sin cifras) y pide un piloto.

FIRST VIEWPORT: Escritorio 1440: barra de 64 px (logotipo, «Mapa en vivo», ES/EN, «Solicita un piloto» claro bajo). Portada a dos columnas: a la izquierda el titular Poppins (hasta 76 px) «Que nadie dé más vueltas para aparcar.», la entradilla, «Solicita un piloto» (blanco roto, 52 px) y «Ver Russafa en directo»; a la derecha, cinco plazas vistas desde arriba sobre marino hondo y el aviso «Se acaba de liberar una plaza». Debajo, la franja en vivo de Russafa. Sin antetítulo ni fila de cifras bajo el titular (prohibidos por el suelo de oficio: la fila «1 · 0 · 0» se cayó en la construcción). Móvil: apilado, la fila a todo el ancho y el botón de la cabecera se queda en «Piloto».

FORM: «Expediente técnico para el ayuntamiento», posición 5 de mi lista ordenada; semilla 4785ecb9 (repartidas 5, 3, 4; manda la 5). Sin ronda de elección: Dani dio luz verde («Sí, fase 5») y el encargo fija cada apartado. Code-led: no hay generación de imágenes.
- Gesto propio: la plaza que se libera y se convierte en el icono; en «Cómo funciona», «Aparca un coche» recorre la cadena real (distancia bajo el umbral → `OCUPADA:1` → el punto del móvil pasa a cuadrado rojo); en «El problema», «Sin HUECO / Con HUECO» sobre la foto.
- Movimiento: salida exponencial corta, revelados de 8 px una sola vez, señales que viajan entre pasos; nada en bucle salvo el halo de lo libre.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Finish (4 dic 2026)

Revisión hecha en línea, sin subagentes. Detector en una pasada (`impeccable detect --json` sobre landing.html, landing.css y landing.js): 59 hallazgos.
- 7 `undersized-ui-text`: falso positivo (el número de apartado iba en `em` del H2: 17–26 px reales). Aun así, ahora tiene un tamaño explícito.
- 7 `cramped-padding`: falsos positivos. La franja en vivo tiene el aire en su envoltorio interior, la foto llena su marco a propósito, chips, sellos e iniciales centran su contenido, y fórmula y aviso de enviado usan tokens que el análisis estático no resuelve.
- 45 avisos de escala (tamaños y radios fuera de DESIGN.md): resueltos. La landing se reduce a una escala corta (portada, apartado, entradilla, nota y cifra, más título, texto, etiqueta y datos) y a los radios s, control, m y l, todo documentado en DESIGN.md. Los radios que quedan son geometría de ilustración (bahías, coches, móvil).
- 1 color: artefacto de leer la macro Jinja.

Revisión visual: escritorio 1440 y móvil 390, una ronda de arreglos y otra de confirmación. Arreglos:
- La ruta directa de la foto no se dibujaba (trazos en unidades de `pathLength`).
- El foco tras enviar se perdía (`x-show` muestra en el siguiente fotograma).
- La fórmula del CO₂ se partía en dos líneas.
- En el móvil, la cadena arrancaba a medio ver: ahora arranca al ver el sensor y el botón flota.
- La tabla se estrechaba en el móvil (además, roles ARIA para no perder la semántica).
- El rótulo del umbral asomaba por detrás del coche.
- Los enlaces del pie iban alineados a la derecha en el móvil.

Accesibilidad:
- Enlace de salto, puntos de referencia e índice con `aria-current`.
- Grupo de radios con leyenda, y `aria-live` en la foto y en la cadena.
- Errores con `aria-invalid` y `aria-describedby`, y foco en el primero.
- Foco en «Solicitud recibida».
- Con movimiento reducido, estados finales sin esperas.
- Sin JS, el formulario envía y vuelve con `?piloto=gracias|error`.

Rásteres publicados: `app/static/img/aparcamiento-noche-1600.jpg` y `-900.jpg` (Pexels 29206202), con su procedencia en `app/static/img/LEEME.md`. Capturas de revisión en `.impeccable/review/landing-*.png`.

Veredicto: se publica como fase 5. Queda contenido de Dani como `[PENDIENTE: …]`: cifras del problema con fuente, precio, alcance del piloto, conectividad final, roles, fotos y apellido, render de la carcasa y fotógrafo de Pexels.

