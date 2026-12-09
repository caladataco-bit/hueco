---
name: HUECO
description: "Aparca a la primera: plazas libres en tiempo real, contadas por un sensor en cada plaza."
colors:
  verde-libre: "#16C172"
  rojo-ocupada: "#EF4444"
  rojo-ocupada-texto: "#F87171"
  amarillo-vial: "#F5C230"
  marino: "#0F1B2D"
  marino-hondo: "#0A1422"
  superficie-1: "#152236"
  superficie-2: "#1B2A41"
  superficie-3: "#23354F"
  blanco-roto: "#F6F7F4"
  texto-2: "#AEB7C6"
  texto-3: "#8893A8"
  gris-eslogan: "#4C5667"
  borde: "rgb(246 247 244 / .10)"
  borde-fuerte: "rgb(246 247 244 / .18)"
  linea-plaza: "rgb(246 247 244 / .30)"
  calor-1: "#44536C"
  calor-2: "#647289"
  calor-3: "#8793A7"
  calor-4: "#ABB5C5"
  calor-5: "#D5DBE5"
typography:
  display:
    fontFamily: "JetBrains Mono, ui-monospace, SF Mono, Menlo, Consolas, monospace"
    fontSize: "52px"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "-0.04em"
    fontFeature: "tnum"
  headline:
    fontFamily: "Poppins, ui-sans-serif, system-ui, sans-serif"
    fontSize: "22px"
    fontWeight: 600
    lineHeight: 1.15
    letterSpacing: "-0.015em"
  title:
    fontFamily: "Poppins, ui-sans-serif, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 600
    lineHeight: 1.2
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif"
    fontSize: "12px"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "0.04em"
  data:
    fontFamily: "JetBrains Mono, ui-monospace, SF Mono, Menlo, Consolas, monospace"
    fontSize: "14px"
    fontWeight: 600
    lineHeight: 1
    fontFeature: "tnum"
  portada:
    fontFamily: "Poppins, ui-sans-serif, system-ui, sans-serif"
    fontSize: "clamp(40px, 5.6vw, 76px)"
    fontWeight: 600
    lineHeight: 1.02
    letterSpacing: "-0.035em"
  apartado:
    fontFamily: "Poppins, ui-sans-serif, system-ui, sans-serif"
    fontSize: "clamp(30px, 3.5vw, 46px)"
    fontWeight: 600
    lineHeight: 1.08
    letterSpacing: "-0.025em"
  entradilla:
    fontFamily: "Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "clamp(17px, 1.4vw, 20px)"
    fontWeight: 400
    lineHeight: 1.55
  nota:
    fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.5
  cifra:
    fontFamily: "JetBrains Mono, ui-monospace, SF Mono, Menlo, Consolas, monospace"
    fontSize: "28px"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "-0.02em"
    fontFeature: "tnum"
rounded:
  s: "6px"
  control: "12px"
  m: "14px"
  l: "20px"
  icono: "26%"
  pildora: "999px"
spacing:
  e-1: "4px"
  e-2: "8px"
  e-3: "12px"
  e-4: "16px"
  e-5: "24px"
  e-6: "32px"
  e-7: "48px"
components:
  boton-primario:
    backgroundColor: "{colors.verde-libre}"
    textColor: "{colors.marino}"
    rounded: "{rounded.m}"
    height: "52px"
    padding: "0 24px"
  boton-secundario:
    backgroundColor: "{colors.superficie-2}"
    textColor: "{colors.blanco-roto}"
    rounded: "{rounded.m}"
    height: "48px"
    padding: "0 24px"
  boton-secundario-hover:
    backgroundColor: "{colors.superficie-3}"
  boton-claro:
    backgroundColor: "{colors.blanco-roto}"
    textColor: "{colors.marino}"
    rounded: "{rounded.m}"
    height: "48px"
    padding: "0 24px"
  boton-claro-bajo:
    backgroundColor: "{colors.blanco-roto}"
    textColor: "{colors.marino}"
    rounded: "{rounded.control}"
    height: "40px"
    padding: "0 16px"
  boton-claro-alto:
    backgroundColor: "{colors.blanco-roto}"
    textColor: "{colors.marino}"
    rounded: "{rounded.m}"
    height: "52px"
    padding: "0 24px"
  boton-fantasma:
    textColor: "{colors.texto-2}"
    rounded: "{rounded.m}"
    height: "48px"
    padding: "0 24px"
  boton-icono:
    backgroundColor: "{colors.superficie-2}"
    textColor: "{colors.texto-2}"
    rounded: "{rounded.control}"
    size: "40px"
  pildora:
    backgroundColor: "{colors.superficie-1}"
    textColor: "{colors.texto-2}"
    typography: "{typography.label}"
    rounded: "{rounded.pildora}"
    height: "28px"
    padding: "0 11px 0 9px"
  etiqueta-simulado:
    textColor: "{colors.texto-3}"
    typography: "{typography.label}"
    rounded: "{rounded.pildora}"
    height: "20px"
    padding: "0 7px"
  segmentos:
    backgroundColor: "{colors.marino-hondo}"
    rounded: "{rounded.control}"
    padding: "3px"
  segmento-activo:
    backgroundColor: "{colors.superficie-3}"
    textColor: "{colors.blanco-roto}"
    rounded: "9px"
    height: "34px"
    padding: "0 10px"
  tarjeta:
    backgroundColor: "{colors.superficie-1}"
    rounded: "{rounded.l}"
    padding: "16px"
  aviso:
    backgroundColor: "{colors.superficie-2}"
    textColor: "{colors.blanco-roto}"
    rounded: "16px"
    padding: "10px 10px 10px 14px"
  fila-tablero:
    rounded: "{rounded.control}"
    padding: "11px 8px"
  bahia:
    width: "13px"
    height: "17px"
  campo:
    backgroundColor: "{colors.marino-hondo}"
    textColor: "{colors.blanco-roto}"
    rounded: "{rounded.control}"
    height: "44px"
    padding: "10px 12px"
  marca-pendiente:
    textColor: "{colors.blanco-roto}"
    rounded: "{rounded.s}"
    padding: "1px 6px"
  ficha-pitch:
    backgroundColor: "{colors.marino}"
    textColor: "{colors.blanco-roto}"
    rounded: "{rounded.l}"
    padding: "40px"
  formula-pitch:
    backgroundColor: "{colors.superficie-2}"
    textColor: "{colors.texto-2}"
    rounded: "16px"
    padding: "18px 20px"
---

# Design System: HUECO

## Overview

**Creative North Star: "El panel de llegadas del aparcamiento"**

HUECO se lee como la pantalla de una parada de autobús, pero para aparcar: el mapa dice dónde y un tablero en vivo ordena las calles por cercanía. Cada cambio hace tic en su sitio: los dígitos ruedan, una plaza que se libera brota con un halo, y nada salta de lugar sin motivo. La base es el azul marino del icono; el verde del punto del logo es el único acento y siempre significa lo mismo: libre, o la acción que te lleva a una plaza libre.

El sistema es sobrio y oscuro, con mucho aire, tarjetas marino un punto más claras que el fondo, bordes finos de blanco roto y esquinas de la familia del icono. Huye de la plantilla genérica, de lo poco serio y del aspecto de web municipal antigua: aquí no hay rejillas de tarjetas con icono, ni gradientes, ni cristales decorativos. En el móvil, el mapa es dueño de la pantalla y todo lo demás vive en una hoja inferior.

La honestidad también es visual: lo simulado lleva su etiqueta («Demo», «VIRTUAL», «Simulada»), la plaza física es la única pintada de amarillo vial y solo dice «EN DIRECTO» cuando el Arduino contesta.

La landing para ayuntamientos (`/`) habla el mismo idioma con más voz: es un expediente técnico (portada, índice y siete apartados numerados) con el prototipo funcionando dentro. Su acción principal, «Solicita un piloto», va en blanco roto, porque no lleva a una plaza libre.

**Key Characteristics:**
- Azul marino en capas (fondo hondo → marino → tres superficies), sin grises neutros.
- Verde solo para «libre» y para la acción que lleva a una plaza libre (en el panel de administración la acción principal es blanco roto); rojo solo para «ocupada»; amarillo solo para la plaza física.
- Estado siempre por forma y texto además del color: punto redondo, cuadrado redondeado, cuadrado hueco.
- Cifras en vivo en JetBrains Mono tabular que ruedan dígito a dígito.
- La U de la plaza vista desde arriba como motivo: bahías del tablero y separadores de fila.
- Movimiento corto con salida exponencial; todo se queda quieto con `prefers-reduced-motion`.
- En la landing, lo que falta se ve: `[PENDIENTE: …]` y `[FOTO: …]` en una marca discontinua, nunca una cifra de relleno.

## Colors

Una paleta de marca cerrada medida en los PNG del logo: marino de base, verde de estado y blanco roto, con rojo y amarillo vial como únicos añadidos.

### Primary
- **Verde Plaza Libre** (verde-libre): el punto del logo. Marca las plazas libres (punto con halo), las cifras de plazas libres y el botón principal «Llévame a la más cercana». En una pantalla no debería haber más verde que ese.

### Secondary
- **Rojo Ocupada** (rojo-ocupada): plazas ocupadas en el mapa y en las bahías del tablero. Para texto pequeño sobre marino se usa **Rojo Ocupada Legible** (rojo-ocupada-texto), un punto más claro («Completo», aviso de plaza tachada).

### Tertiary
- **Amarillo Pintura Vial** (amarillo-vial): reservado a la plaza física HUE-000 (anillo del marcador, borde de su chip, identificador del sensor, píldora del estado de su placa) y a las marcas del medidor de distancia (umbral y muestra), incluida la línea de 40 cm de la gráfica del panel. Nada más.

### Neutral
- **Azul Marino HUECO** (marino): fondo de la página, de la barra superior y de la hoja; es el azul del icono.
- **Marino Hondo** (marino-hondo): el suelo del plano de calles, un punto más oscuro que el fondo para que las calles y los puntos resalten.
- **Superficies 1, 2 y 3** (superficie-1, superficie-2, superficie-3): el mismo marino un punto más claro en cada capa. 1 para tarjetas y píldoras, 2 para botones secundarios, avisos y controles del mapa, 3 para hover y elementos seleccionados.
- **Blanco Roto** (blanco-roto): texto principal, marcador de origen («Tú», «Mercat») y foco.
- **Tinta Azulada 2** (texto-2): texto secundario, 8,4:1 sobre el fondo.
- **Tinta Azulada 3** (texto-3): notas, leyendas y nombres de calle, 5,6:1 sobre el fondo y 4,7:1 sobre superficie-2.
- **Gris Eslogan** (gris-eslogan): el «APARCA A LA PRIMERA» del logotipo claro; no se usa para texto de interfaz.
- **Bordes** (borde, borde-fuerte): blanco roto al 10 % para separar y al 18 % para contornos de elementos flotantes.
- **Línea de Plaza** (linea-plaza): blanco roto al 30 %, la pintura de las bahías en U.
- **Rampa de Calor** (calor-1 a calor-5): cinco pasos del marino al blanco roto, solo para el mapa de calor de ocupación del panel; cada paso es un tramo de 20 % del tiempo ocupada y el más claro es el más ocupado. Es un dato, no un estado: nunca verde ni rojo.

### Named Rules
**The Color-Is-State Rule.** El color solo lleva estado. Verde = libre (o la acción que lleva a una libre), rojo = ocupada, amarillo = la plaza física. Un aviso, un enlace o una decoración nunca toman uno de estos colores.

**The Six Colors Rule.** Marino, verde, blanco roto, gris del eslogan, rojo y amarillo vial: nada más de colores. Las superficies y tintas son variaciones del marino y del blanco roto, nunca grises neutros.

## Typography

**Display Font:** Poppins (con ui-sans-serif, system-ui)
**Body Font:** Inter (con ui-sans-serif, system-ui, -apple-system, Segoe UI)
**Label/Mono Font:** JetBrains Mono (con ui-monospace, SF Mono, Menlo)

**Character:** Poppins es la geometría gruesa del logotipo y pone la voz de los titulares; Inter carga el texto con claridad a cualquier tamaño, y JetBrains Mono es la tipografía de los datos: cifras tabulares que no bailan al cambiar.

### Hierarchy
- **Display** (JetBrains Mono 600, 52 px; 64 px desde 900 px y 80 px desde 1600 px; interlineado 1; −0,04 em): la cifra de plazas libres, en verde, dentro de la frase del titular. En el panel de administración, la ocupación de ahora va a 56 px (52 px en el móvil) en blanco roto, con el «%» a la mitad en tinta 2, y la distancia del sensor a 88 px (72 px en el móvil).
- **Headline** (Poppins 600, 22 px; 24 px en escritorio y 28 px en proyector; 1,15): el titular del resumen («plazas libres en Russafa»).
- **Title** (Poppins 600, 16 px; 1,2): títulos de sección y de tarjeta («Libres por calle», «Ábrelo en tu móvil»); la calle de destino sube a 19 px.
- **Body** (Inter 400, 16 px; 1,5): texto corrido. Las filas del tablero usan Inter 500 a 15 px (16 px en proyector), y las notas, de 12,5 a 14 px en las tintas 2 y 3.
- **Label** (Inter 600, 12 px; +0,04 em): píldoras, selector de idioma, chips de estado y nombres de avenidas en el mapa (en mayúsculas). Nunca por debajo de 12 px.
- **Data** (JetBrains Mono 600, 14 px; cifras tabulares): libres por calle, distancias, identificador del sensor, URL del QR y escala del medidor.

La landing añade cinco pasos y no usa ninguno más:
- **Portada** (Poppins 600, de 40 a 76 px según el ancho; 1,02; −0,035 em): el titular, como mucho 13 caracteres por línea.
- **Apartado** (Poppins 600, de 30 a 46 px; 1,08; −0,025 em): el título de cada apartado, con su número delante en Mono, tinta 3 y algo más de la mitad del tamaño.
- **Entradilla** (Inter 400, de 17 a 20 px; 1,55; tinta 2): la de la portada, la de cada apartado y el texto junto al formulario; 50–62 caracteres por línea.
- **Nota** (Inter 400, 13 px; 1,5; tinta 3): pies de figura, avisos de «de ejemplo» y créditos.
- **Cifra** (JetBrains Mono 600, 28 px; −0,02 em): las plazas libres de la franja en vivo y los números de los ODS.

El modo pitch (proyector) añade tres pasos, fluidos con la pantalla:
- **Pitch cifra** (JetBrains Mono 600, de 80 a 120 px; 1; −0,04 em): las plazas libres, en verde. Los minutos y el CO₂ estimados van en la misma Mono hasta 56 px, en blanco roto, y la distancia de la ficha hasta 64 px.
- **Pitch estado** (Poppins 600, el 15 % del ancho de la ficha, de 44 a 128 px; 0,95; mayúsculas): LIBRE, OCUPADA o SIN DATO en la ficha de HUE-000, del color de su estado.
- **Pitch QR** (Poppins 600, de 36 a 64 px; 1,05): el titular del QR grande.
Los nombres de las cifras van en Inter 600 de 16 a 20 px, en tinta 2.

Dentro de los apartados, los subtítulos son **Title** (16 px), el texto **Body** (16 px), lo secundario 14 px y las etiquetas 12 px. Los textos dentro de las ilustraciones (el rótulo del umbral, la pantalla del móvil) escalan con su dibujo.

### Named Rules
**The Rolling Digits Rule.** Toda cifra que cambia en vivo rueda dígito a dígito (600 ms, salida exponencial) en su sitio; la columna no se mueve, solo los dígitos. Con movimiento reducido cambia sin animación.

**The Mono-Is-Data Rule.** JetBrains Mono solo para números, medidas, identificadores y direcciones; nunca como disfraz «técnico» de un texto. En la landing también los números de apartado y las líneas del protocolo serie (`2`, `OCUPADA:1`).

## Layout

Móvil primero. Por debajo de 900 px, el mapa ocupa toda la pantalla bajo una barra compacta (icono, título, píldora «En vivo» e idioma) y el resto vive en una hoja inferior con tres alturas. Asomada enseña la cifra, el botón principal, la cabecera del tablero y la primera fila. Mini baja hasta la tarjeta del destino para que se vea el mapa. Abierta enseña todo el panel. La hoja nunca tapa más del 60 % de la pantalla y se arrastra con el asa.

Desde 900 px, una columna de 400 px a la izquierda con lo mismo y el QR fijo abajo, y el mapa a la derecha. La barra superior mide 64 px. Desde 1600 px (proyector), la columna pasa a 460 px y la letra sube un punto para leerse desde el fondo de la sala. Por debajo de 420 px se oculta el idioma activo del selector.

El ritmo es de múltiplos de 4 (4, 8, 12, 16, 24, 32 y 48 px): grupos apretados dentro de una tarjeta, 24 px entre bloques del panel. Las capas flotantes sobre el mapa (avisos, controles) respetan la hoja: el encuadre del mapa descuenta su altura visible.

El panel de administración usa el mismo plano como mesa de trabajo. En escritorio lleva una barra de 64 px, un raíl de pestañas de 84 px (icono SVG y rótulo), un dock de 420 px con la pestaña activa y el plano en el resto. Por debajo de 1280 px el raíl baja a 80 px y el dock a 372 px. El dock se desplaza por dentro; la página no. Por debajo de 900 px todo se apila: barra fija de 56 px, plano de 42 dvh (mínimo 260 px), pestañas en una fila desplazable que se queda fija bajo la barra, y el contenido de la pestaña debajo. La barra del móvil se queda con el icono, la píldora de la placa y Salir, y la de alertas vuelve en cuanto hay una abierta.

El modo pitch (`/admin/pitch`) ocupa la pantalla entera y no se desplaza. Un raíl del 29 % del ancho (de 380 a 560 px) lleva el tablero arriba y, abajo, la plaza física y el QR; el plano va a sangre en el resto. Está pensado para 1920 × 1080: desde 1600 px la letra sube un punto y los puntos del plano crecen ×1,5 (×1,3 por debajo). Por debajo de 860 px de alto el raíl se aprieta, y aguanta hasta 1280 × 720. Los controles flotan abajo, centrados, y se esconden con el cursor a los 3 s sin mover el ratón.

La landing va en una columna de 1200 px como máximo, con márgenes de 20 a 56 px y la barra fija de 64 px (56 px en el móvil, donde el botón se queda en «Piloto»). La portada va a dos columnas desde 960 px: texto a la izquierda y la fila de plazas a la derecha. Desde 1100 px el expediente se parte en un índice fijo de 200 px a la izquierda y los apartados a la derecha; por debajo, el índice es una caja al principio. Los apartados se separan de 72 a 128 px y cada cabecera lleva encima la U plana. En «Cómo funciona» los tres pasos van en fila desde 880 px; en el móvil se apilan y el botón «Aparca un coche» flota abajo mientras se ve la cadena.

## Elevation & Depth

Profundidad por capas tonales: cada capa es el mismo marino un punto más claro (marino-hondo para el plano, marino para la página, superficie-1 a superficie-3 para lo que se apoya encima), separadas por bordes finos de blanco roto. Las sombras solo aparecen en lo que flota sobre el mapa (avisos, chip del sensor, tooltips, controles, hoja inferior) y siempre llevan desplazamiento y desenfoque.

### Shadow Vocabulary
- **Apoyo** (`box-shadow: 0 1px 2px rgb(3 8 16 / .35), 0 4px 12px rgb(3 8 16 / .25)`): chips, tooltips y controles del mapa.
- **Flotante** (`box-shadow: 0 2px 4px rgb(3 8 16 / .35), 0 16px 40px rgb(3 8 16 / .45)`): avisos y la hoja inferior del móvil.

### Named Rules
**The Tonal-Layers Rule.** Lo que está en la página se separa por tono y borde, no por sombra. Una tarjeta del panel no lleva sombra; un aviso que flota sobre el mapa, sí.

## Shapes

Las esquinas salen del icono: su radio es el 26 % del lado. Los botones usan 14 px (el 26 % de un botón de 52 px), las tarjetas 20 px, los avisos 16 px, las filas, los botones de icono y los controles 12 px, y las píldoras y el selector de idioma son cápsulas. La hoja inferior tiene 24 px arriba. Lo que va dentro de un control con aire alrededor es concéntrico: el segmento activo, a 3 px del borde de un control de 12 px, lleva 9 px, y los elementos de lista dentro de una tarjeta, 10 px. Las marcas de datos son casi rectas: celdas del mapa de calor de 3 px y muestras de leyenda y barras de 2 px. Los 12 px de los controles son un paso propio de la escala (`rounded.control`): campos, botones bajos, botones de icono, controles segmentados y filas. Las ilustraciones (bahías, coches, el móvil de «Cómo funciona») tienen su propia geometría y no cuentan como componentes.

La U es el motivo: la plaza vista desde arriba. Cada plaza del tablero es una bahía en U (línea de 2 px al 30 %, abierta por arriba, esquinas inferiores de 5 px) con su estado dentro: punto verde si está libre y bloque rojo si está ocupada. Las filas del tablero se separan con una U muy plana: línea fina con dos patas de 5 px. En el mapa, libre es un círculo de 12 px con halo que late, ocupada un cuadrado de esquinas de 3 px y sin dato un cuadrado hueco con contorno gris. El sensor físico es un punto mayor (15 px) con anillo amarillo.

## Components

### Buttons
Firmes y directos: un solo botón principal por pantalla.
- **Shape:** esquinas de la familia del icono (14 px), altura mínima 48 px (52 px el principal).
- **Primary:** verde plaza libre con texto marino, Inter 600 15 px, icono SVG de 18 px; a todo el ancho en el panel («Llévame a la más cercana», «Abrir ruta en Google Maps»).
- **Hover / Focus:** el principal se aclara un 8 % (brightness 1.08) y todos se encogen al 98 % al pulsar; foco con contorno blanco roto de 2 px y 3 px de separación.
- **Secondary / Ghost:** secundario en superficie-2 con borde al 18 % («Ir a la siguiente»); fantasma sin fondo, en tinta 2, para acciones menores («Otra plaza»). Botón de icono de 40 px en superficie-2 para cerrar o encuadrar.
- **Panel de administración:** ninguna acción del panel lleva a una plaza libre, así que la principal es blanco roto con texto marino («Dar de alta», «Guardar», «Entrar»), nunca verde. Se aclara un 6 % al pasar por encima. En barras y fichas se usa la versión baja: 40 px, esquinas de 12 px, Inter 600 14 px. Las acciones que fuerzan un estado («Ocupar», «Liberar») llevan delante la marca del estado al que llevan.

### Chips
- **Style:** la píldora de estado es una cápsula de 28 px en superficie-1 con borde al 10 %, Inter 600 12 px y un punto de 8 px; «En vivo» lleva el punto verde con latido. El chip del sensor físico es marino con borde amarillo al 55 % y esquinas de 8 px.
- **State:** el selector de idioma es una cápsula con la opción activa en superficie-3 y texto blanco roto; las inactivas en tinta 3.
- **Simulado:** la etiqueta «Simulado» es una cápsula de 20 px sin fondo, con borde al 18 % y Inter 600 12 px en tinta 3, junto al nombre del dato. Va en cada cifra del panel que cuente plazas simuladas, también en la cifra grande de ocupación.

### Cards / Containers
- **Corner Style:** 20 px (tarjetas del panel), 16 px (avisos).
- **Background:** superficie-1 en el panel; superficie-2 para lo que flota sobre el mapa.
- **Shadow Strategy:** ninguna en el panel; «Flotante» en avisos (ver Elevation & Depth).
- **Border:** 1 px de blanco roto al 10 % (al 18 % si flota).
- **Internal Padding:** 16 px (12 px en la tarjeta del QR).

### Navigation
- **Style:** barra superior en marino con borde inferior al 10 %: icono (móvil) o logotipo (escritorio), título de la página en Poppins 600 16 px (con un separador vertical en escritorio), píldora de conexión y selector de idioma ES/EN. Sin menús: cada página hace una cosa.

### Tablero de llegadas
Firma del sistema. Una lista ordenada por cercanía; cada fila es un botón con el nombre de la calle (el prefijo «Carrer de» en tinta 3 y el nombre en blanco roto), la distancia a su plaza libre más cercana en mono a la derecha («Completo» en rojo legible si no hay ninguna), una bahía en U por plaza y el número de libres en mono verde que rueda. Hover y fila enfocada en superficie-1; al enfocar una calle, el resto de puntos del mapa baja al 20 % de opacidad. En la bahía, una plaza que se libera brota.

### Marcadores del mapa
Libre: círculo verde de 12 px con halo que late (3 s, escalonado en ángulo áureo para que no latan a la vez). Ocupada: cuadrado rojo con esquinas de 3 px y un aro del color del suelo. Sin dato: cuadrado hueco con contorno gris. La plaza que se acaba de liberar late tres veces seguidas (1,4 s). El destino lleva la etiqueta «Tu plaza» en blanco roto y una línea discontinua desde el origen.

### Avisos
Una tarjeta flotante (superficie-2, 16 px, sombra flotante) con el icono, «Se acaba de liberar una plaza», la calle y la distancia, y un botón verde «Ir». Entran subiendo 8 px con un fundido; como mucho dos a la vez y solo para plazas a menos de 250 m. Se pausan con el ratón o el foco encima.

### Controles segmentados
Para elegir una opción entre pocas (velocidad del simulador, estado de un lead, tipo de plaza). Es una cápsula de 12 px en marino hondo con borde al 10 % y 3 px de aire. La opción activa sube a superficie-3 con texto blanco roto, y las demás quedan en tinta 3 (Inter 600 13 px, 34 px de alto). Los interruptores del panel van en blanco roto cuando están encendidos, nunca en verde.

### Campos de formulario
Campo en marino hondo con borde al 18 %, esquinas de 12 px y 44 px de alto; en la landing, 48 px y letra de 16 px para que el móvil no amplíe la página al escribir. Rótulo encima en Inter 600 13–14 px, «(opcional)» en tinta 3 y los obligatorios con «*» explicado arriba. Foco con contorno blanco roto de 2 px. **Error:** borde y anillo de blanco roto y un mensaje debajo con un icono de aviso dibujado; nunca rojo, porque el rojo es «ocupada». La casilla de consentimiento es un cuadrado de 22 px que se rellena de blanco roto con la marca en marino.

### Desplegables
«Ver las lecturas como tabla», «Puertos USB vistos» y «Dados de baja» se abren con un chevron dibujado de 14 px (una máscara SVG del color del texto) que gira 90° al abrir. No llevan el triángulo del navegador.

### Panel de administración
El plano de Russafa es la mesa de trabajo, y cada pestaña le cambia la lente:
- **Arduino:** vuela a HUE-000.
- **Alertas:** deja encendidos solo los sensores mudos.
- **Plazas:** pone la mira para colocar uno nuevo con un clic.
- **Resumen:** vuelve a la vista de conjunto.

Un chip «Lente: …» arriba a la izquierda dice qué se está viendo. La plaza elegida abre su ficha, el inspector: una tarjeta flotante de 352 px arriba a la derecha (marino, 20 px, borde al 18 %, sombra flotante), que en el móvil pasa a hoja inferior.

Las piezas del panel:
- **Medida:** la distancia del sensor en Mono grande.
- **Medidor:** una barra de 0 a 300 cm en blanco roto con la marca amarilla de 40 cm. La tarjeta de la medida se tiñe de rojo (12 %, borde al 35 %) solo cuando el Arduino dice OCUPADA:1; la barra no cambia nunca de color.
- **Gráfica de 60 s:** una línea blanca de 2 px sobre marino hondo, con la línea amarilla del umbral y las franjas de «ocupada» en rojo muy apagado. La escala vertical es la menor (100, 150, 200 o 300 cm) en la que cabe el último minuto.
- **Consola serie:** en Mono. La dirección se dibuja con flechas (→ enviado, ← recibido), nunca con colores, y las líneas del sondeo automático van al 55 %.
- **Mapa de calor:** 7 × 24 celdas con la rampa de calor, que se lee como una tabla de verdad.

**The Lens Rule.** Lo que la pestaña no mira baja al 16 % de opacidad en el plano; la plaza elegida nunca se apaga.

### Landing: el expediente
Las piezas de `/`, de arriba abajo:
- **Portada:** titular, entradilla, «Solicita un piloto» (blanco roto, 52 px) y «Ver Russafa en directo» (secundario). A la derecha, la fila de plazas: cinco bahías en U vistas desde arriba sobre marino hondo, con coches rojos. El de en medio se va, el sensor hace ping, la U se pone blanca y brota el punto verde que late: el icono de HUECO. Después entra el aviso «Se acaba de liberar una plaza». Se puede repetir con un botón de icono.
- **Franja en vivo:** píldora «En vivo», «Russafa ahora» y las plazas libres en **Cifra** verde que rueda, con la nota honesta de lo simulado.
- **Índice:** cada entrada lleva una bahía, el número en Mono y el nombre. La que se está leyendo se enciende en blanco roto, con un punto dentro de la U; nunca una raya de color al lado.
- **Apartados:** número en Mono más título, entradilla y contenido; encima de cada cabecera, la U plana.
- **Foto cenital (01):** «Sin HUECO / Con HUECO» con un control segmentado. Sin HUECO, la vuelta a la manzana a trazos blancos. Con HUECO, aparecen las marcas (punto verde libre, cuadrado rojo ocupada), se dibuja la ruta directa y la etiqueta «Tu plaza» en blanco roto. Se pasa a «Con HUECO» sola una vez, salvo con movimiento reducido. Debajo, las cifras del problema como filas de datos, con una nota que dice cuál es estimación propia del equipo y dónde está la fuente del resto.
- **Cadena (02):** sensor de perfil (raya amarilla del umbral, ondas, LED), consola del servidor con flechas → ← y las respuestas reales del protocolo, y un móvil con el plano. «Aparca un coche» la recorre entera; entre paso y paso viaja una señal blanca.
- **Ficha técnica (03):** filas `dt`/`dd` separadas por la U plana, junto al hueco para la foto de la carcasa.
- **Comparativa (04):** tabla de verdad con la columna de HUECO en superficie-1. En el móvil, cada fila pasa a bloque con el nombre de la columna delante.
- **ODS (05):** sellos de 76 px con el número en **Cifra** y la fórmula del CO₂ evitado: una línea por término, con el operador delante y el valor `[PENDIENTE: …]`.
- **Equipo (06):** iniciales en un cuadrado discontinuo del radio del icono (las fotos son `[FOTO: …]`).
- **Solicita un piloto (07):** formulario en una tarjeta de superficie-1. Al enviarlo, el formulario se sustituye por «Solicitud recibida», con el icono, y el foco va ahí.

### Modo pitch: el plano de cine
La vista para el proyector. Se maneja con el teclado mientras la otra mano está sobre el sensor.
- **Tablero:** tres filas separadas por la U plana. Plazas libres en **Pitch cifra** verde, con «de 48», la etiqueta «Simulado» y la nota de qué cuenta. Minutos ahorrados y CO₂ evitado, con la etiqueta «Estimado» y un icono de información dibujado. Debajo, «Contando desde las 18:42 · 37 aparcamientos».
- **Fórmula:** tarjeta flotante a la derecha de su fila, sobre el plano (superficie-2, 16 px, borde al 18 %, sombra flotante). Sale al pasar, al enfocar la fila o con F. Con F salen las dos: la de minutos crece hacia arriba y la del CO₂ hacia abajo, así no se pisan. Lleva la ecuación, la cuenta con los números de ahora y la nota de qué se supone. Si falta un supuesto, la cifra es «—» con «Falta un supuesto» y la fórmula enseña su `[PENDIENTE: …]`.
- **Plaza física:** botón-tarjeta en superficie-1 con el punto del plano (anillo amarillo), el ID en Mono, la calle, el estado en Poppins mayúsculas de su color, la distancia y la píldora de la placa. Un clic o R la deja fija; fija, el borde pasa a amarillo.
- **Ficha grande:** cuando HUE-000 cambia, sale en el mismo instante sobre la mitad derecha del plano (marino, 20 px, borde al 18 %, sombra flotante; 48 % del ancho del plano y como mucho 760 px). Crece desde el lado de la plaza (de 0,94 y 28 px a la izquierda, 600 ms). Lleva el estado en **Pitch estado** a todo lo ancho. Debajo, la bahía en U amarilla de 8 px: libre con el punto verde que late, ocupada con el coche rojo que entra desde arriba, sin dato con un cuadrado discontinuo. Al lado, la medida en Mono, el medidor blanco con la marca amarilla de 40 cm y «Lo decide el sensor · OCUPADA:1». El plano vuela detrás (1,1 s, zoom 19) hasta dejar la plaza al 28 % del ancho, y el resto de plazas baja al 16 % (The Lens Rule). Se recoge sola a los 8 s sin cambios. Con movimiento reducido el encuadre es directo y nada escala.
- **Controles:** cápsula marino de 16 px abajo, con botones de 40 px y su tecla en un `kbd` Mono. Encendido es superficie-3 con texto blanco roto, nunca verde. Los avisos de tecla son píldoras de superficie-2 justo encima.
- **QR grande (Q):** sobre el plano en vivo, que sigue moviéndose detrás bajo una capa marino hondo al 88 %. El QR va en blanco a 460 px, con el titular en **Pitch QR** y la dirección en Mono. No lleva foto.

**The Pending-Is-Visible Rule.** Lo que falta (fotos y roles del equipo, la foto de la carcasa) se escribe `[PENDIENTE: …]` o `[FOTO: …]`. Se pinta como una marca de borde discontinuo blanco roto al 50 %, esquinas de 6 px y texto blanco roto en Inter 600. Nunca un número de relleno ni un «lorem». Cada ilustración con cifras lleva su nota («cifras de ejemplo»).

### Fotos
Solo fotos cenitales de aparcamientos, desaturadas, con una capa marino al 50 %, que sube al 68 % cuando se pintan marcas encima. Las marcas dibujadas sobre una foto son de ejemplo y el pie lo dice. Cada foto que se publica lleva su procedencia (origen, licencia, recorte y procesado) en `app/static/img/LEEME.md`. Solo se usa una foto cuando hace falta: el modo pitch no lleva ninguna.

## Do's and Don'ts

### Do:
- **Do** acompañar cada color de estado con forma y palabra: círculo libre, cuadrado ocupado, cuadrado hueco sin dato, y el texto en la fila o el tooltip.
- **Do** escribir las cifras que cambian en JetBrains Mono tabular y hacerlas rodar dígito a dígito (600 ms, `cubic-bezier(.16, 1, .3, 1)`).
- **Do** etiquetar lo simulado en la propia interfaz («Demo», «VIRTUAL», «Simulada») y reservar «EN DIRECTO» para el sensor con el handshake correcto.
- **Do** separar capas por tono del marino y bordes de blanco roto al 10–18 %; sombras solo en lo que flota, con desplazamiento y desenfoque.
- **Do** mantener las esquinas en la familia del icono: 14 px en botones, 20 px en tarjetas, cápsulas en píldoras.
- **Do** dar al mapa todo el campo en el móvil y dejar el resto en la hoja inferior.
- **Do** poner la etiqueta «Simulado» en cada cifra del panel que cuente plazas simuladas, y decir qué cuenta («47 plazas simuladas y HUE-000 (virtual)»).
- **Do** usar blanco roto para la acción principal de la landing («Solicita un piloto»): no lleva a una plaza libre.
- **Do** marcar lo que falta con `[PENDIENTE: …]` y explicar cada ilustración con una nota.
- **Do** enseñar la fórmula de cada cifra estimada (al pasar, al enfocar o con F) y escribir «Falta un supuesto» mientras falte un dato con fuente.

### Don't:
- **Don't** añadir colores fuera de los seis de la marca ni grises neutros.
- **Don't** usar el amarillo vial para nada que no sea la plaza física y su medidor: ni avisos, ni enlaces, ni decoración.
- **Don't** comunicar libre u ocupada solo con color.
- **Don't** pintar el medidor de distancia de verde o rojo: la distancia es un dato y la ocupación la decide el sensor.
- **Don't** usar el verde en botones o interruptores del panel de administración: allí ninguna acción lleva a una plaza libre.
- **Don't** cargar fuentes, librerías ni teselas desde un CDN o un servicio con clave: todo va en local.
- **Don't** caer en la plantilla genérica ni en la web municipal antigua: nada de rejillas de tarjetas con icono, gradientes, texto en degradado o cristal decorativo.
- **Don't** pintar de rojo los errores de un formulario: borde blanco roto, icono y texto.
- **Don't** inventar cifras de mercado ni dejar una cifra de ejemplo sin su nota.
