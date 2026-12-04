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
rounded:
  s: "6px"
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
  boton-fantasma:
    textColor: "{colors.texto-2}"
    rounded: "{rounded.m}"
    height: "48px"
    padding: "0 24px"
  boton-icono:
    backgroundColor: "{colors.superficie-2}"
    textColor: "{colors.texto-2}"
    rounded: "12px"
    size: "40px"
  pildora:
    backgroundColor: "{colors.superficie-1}"
    textColor: "{colors.texto-2}"
    typography: "{typography.label}"
    rounded: "{rounded.pildora}"
    height: "28px"
    padding: "0 11px 0 9px"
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
    rounded: "12px"
    padding: "11px 8px"
  bahia:
    width: "13px"
    height: "17px"
---

# Design System: HUECO

## Overview

**Creative North Star: "El panel de llegadas del aparcamiento"**

HUECO se lee como la pantalla de una parada de autobús, pero para aparcar: el mapa dice dónde y un tablero en vivo ordena las calles por cercanía. Cada cambio hace tic en su sitio: los dígitos ruedan, una plaza que se libera brota con un halo, y nada salta de lugar sin motivo. La base es el azul marino del icono; el verde del punto del logo es el único acento y siempre significa lo mismo: libre, o la acción que te lleva a una plaza libre.

El sistema es sobrio y oscuro, con mucho aire, tarjetas marino un punto más claras que el fondo, bordes finos de blanco roto y esquinas de la familia del icono. Huye de la plantilla genérica, de lo poco serio y del aspecto de web municipal antigua: aquí no hay rejillas de tarjetas con icono, ni gradientes, ni cristales decorativos. En el móvil, el mapa es dueño de la pantalla y todo lo demás vive en una hoja inferior.

La honestidad también es visual: lo simulado lleva su etiqueta («Demo», «VIRTUAL», «Simulada»), la plaza física es la única pintada de amarillo vial y solo dice «EN DIRECTO» cuando el Arduino contesta.

**Key Characteristics:**
- Azul marino en capas (fondo hondo → marino → tres superficies), sin grises neutros.
- Verde solo para «libre» y para la acción principal; rojo solo para «ocupada»; amarillo solo para la plaza física.
- Estado siempre por forma y texto además del color: punto redondo, cuadrado redondeado, cuadrado hueco.
- Cifras en vivo en JetBrains Mono tabular que ruedan dígito a dígito.
- La U de la plaza vista desde arriba como motivo: bahías del tablero y separadores de fila.
- Movimiento corto con salida exponencial; todo se queda quieto con `prefers-reduced-motion`.

## Colors

Una paleta de marca cerrada medida en los PNG del logo: marino de base, verde de estado y blanco roto, con rojo y amarillo vial como únicos añadidos.

### Primary
- **Verde Plaza Libre** (verde-libre): el punto del logo. Marca las plazas libres (punto con halo), las cifras de plazas libres y el botón principal «Llévame a la más cercana». En una pantalla no debería haber más verde que ese.

### Secondary
- **Rojo Ocupada** (rojo-ocupada): plazas ocupadas en el mapa y en las bahías del tablero. Para texto pequeño sobre marino se usa **Rojo Ocupada Legible** (rojo-ocupada-texto), un punto más claro («Completo», aviso de plaza tachada).

### Tertiary
- **Amarillo Pintura Vial** (amarillo-vial): reservado a la plaza física HUE-000 (anillo del marcador, borde de su chip, identificador del sensor) y a las marcas del medidor de distancia (umbral y muestra). Nada más.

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

### Named Rules
**The Color-Is-State Rule.** El color solo lleva estado. Verde = libre (o la acción que lleva a una libre), rojo = ocupada, amarillo = la plaza física. Un aviso, un enlace o una decoración nunca toman uno de estos colores.

**The Six Colors Rule.** Marino, verde, blanco roto, gris del eslogan, rojo y amarillo vial: nada más de colores. Las superficies y tintas son variaciones del marino y del blanco roto, nunca grises neutros.

## Typography

**Display Font:** Poppins (con ui-sans-serif, system-ui)
**Body Font:** Inter (con ui-sans-serif, system-ui, -apple-system, Segoe UI)
**Label/Mono Font:** JetBrains Mono (con ui-monospace, SF Mono, Menlo)

**Character:** Poppins es la geometría gruesa del logotipo y pone la voz de los titulares; Inter carga el texto con claridad a cualquier tamaño, y JetBrains Mono es la tipografía de los datos: cifras tabulares que no bailan al cambiar.

### Hierarchy
- **Display** (JetBrains Mono 600, 52 px; 64 px desde 900 px y 80 px desde 1600 px; interlineado 1; −0,04 em): la cifra de plazas libres, en verde, dentro de la frase del titular.
- **Headline** (Poppins 600, 22 px; 24 px en escritorio y 28 px en proyector; 1,15): el titular del resumen («plazas libres en Russafa»).
- **Title** (Poppins 600, 16 px; 1,2): títulos de sección y de tarjeta («Libres por calle», «Ábrelo en tu móvil»); la calle de destino sube a 19 px.
- **Body** (Inter 400, 16 px; 1,5): texto corrido. Las filas del tablero usan Inter 500 a 15 px (16 px en proyector), y las notas, de 12,5 a 14 px en las tintas 2 y 3.
- **Label** (Inter 600, 12 px; +0,04 em): píldoras, selector de idioma, chips de estado y nombres de avenidas en el mapa (en mayúsculas). Nunca por debajo de 12 px.
- **Data** (JetBrains Mono 600, 14 px; cifras tabulares): libres por calle, distancias, identificador del sensor, URL del QR y escala del medidor.

### Named Rules
**The Rolling Digits Rule.** Toda cifra que cambia en vivo rueda dígito a dígito (600 ms, salida exponencial) en su sitio; la columna no se mueve, solo los dígitos. Con movimiento reducido cambia sin animación.

**The Mono-Is-Data Rule.** JetBrains Mono solo para números, medidas, identificadores y direcciones; nunca como disfraz «técnico» de un texto.

## Layout

Móvil primero. Por debajo de 900 px, el mapa ocupa toda la pantalla bajo una barra compacta (icono, título, píldora «En vivo» e idioma) y el resto vive en una hoja inferior con tres alturas. Asomada enseña la cifra, el botón principal, la cabecera del tablero y la primera fila. Mini baja hasta la tarjeta del destino para que se vea el mapa. Abierta enseña todo el panel. La hoja nunca tapa más del 60 % de la pantalla y se arrastra con el asa.

Desde 900 px, una columna de 400 px a la izquierda con lo mismo y el QR fijo abajo, y el mapa a la derecha. La barra superior mide 64 px. Desde 1600 px (proyector), la columna pasa a 460 px y la letra sube un punto para leerse desde el fondo de la sala. Por debajo de 420 px se oculta el idioma activo del selector.

El ritmo es de múltiplos de 4 (4, 8, 12, 16, 24, 32 y 48 px): grupos apretados dentro de una tarjeta, 24 px entre bloques del panel. Las capas flotantes sobre el mapa (avisos, controles) respetan la hoja: el encuadre del mapa descuenta su altura visible.

## Elevation & Depth

Profundidad por capas tonales: cada capa es el mismo marino un punto más claro (marino-hondo para el plano, marino para la página, superficie-1 a superficie-3 para lo que se apoya encima), separadas por bordes finos de blanco roto. Las sombras solo aparecen en lo que flota sobre el mapa (avisos, chip del sensor, tooltips, controles, hoja inferior) y siempre llevan desplazamiento y desenfoque.

### Shadow Vocabulary
- **Apoyo** (`box-shadow: 0 1px 2px rgb(3 8 16 / .35), 0 4px 12px rgb(3 8 16 / .25)`): chips, tooltips y controles del mapa.
- **Flotante** (`box-shadow: 0 2px 4px rgb(3 8 16 / .35), 0 16px 40px rgb(3 8 16 / .45)`): avisos y la hoja inferior del móvil.

### Named Rules
**The Tonal-Layers Rule.** Lo que está en la página se separa por tono y borde, no por sombra. Una tarjeta del panel no lleva sombra; un aviso que flota sobre el mapa, sí.

## Shapes

Las esquinas salen del icono: su radio es el 26 % del lado. Los botones usan 14 px (el 26 % de un botón de 52 px), las tarjetas 20 px, los avisos 16 px, las filas, los botones de icono y los controles 12 px, y las píldoras y el selector de idioma son cápsulas. La hoja inferior tiene 24 px arriba.

La U es el motivo: la plaza vista desde arriba. Cada plaza del tablero es una bahía en U (línea de 2 px al 30 %, abierta por arriba, esquinas inferiores de 5 px) con su estado dentro: punto verde si está libre y bloque rojo si está ocupada. Las filas del tablero se separan con una U muy plana: línea fina con dos patas de 5 px. En el mapa, libre es un círculo de 12 px con halo que late, ocupada un cuadrado de esquinas de 3 px y sin dato un cuadrado hueco con contorno gris. El sensor físico es un punto mayor (15 px) con anillo amarillo.

## Components

### Buttons
Firmes y directos: un solo botón principal por pantalla.
- **Shape:** esquinas de la familia del icono (14 px), altura mínima 48 px (52 px el principal).
- **Primary:** verde plaza libre con texto marino, Inter 600 15 px, icono SVG de 18 px; a todo el ancho en el panel («Llévame a la más cercana», «Abrir ruta en Google Maps»).
- **Hover / Focus:** el principal se aclara un 8 % (brightness 1.08) y todos se encogen al 98 % al pulsar; foco con contorno blanco roto de 2 px y 3 px de separación.
- **Secondary / Ghost:** secundario en superficie-2 con borde al 18 % («Ir a la siguiente»); fantasma sin fondo, en tinta 2, para acciones menores («Otra plaza»). Botón de icono de 40 px en superficie-2 para cerrar o encuadrar.

### Chips
- **Style:** la píldora de estado es una cápsula de 28 px en superficie-1 con borde al 10 %, Inter 600 12 px y un punto de 8 px; «En vivo» lleva el punto verde con latido. El chip del sensor físico es marino con borde amarillo al 55 % y esquinas de 8 px.
- **State:** el selector de idioma es una cápsula con la opción activa en superficie-3 y texto blanco roto; las inactivas en tinta 3.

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

## Do's and Don'ts

### Do:
- **Do** acompañar cada color de estado con forma y palabra: círculo libre, cuadrado ocupado, cuadrado hueco sin dato, y el texto en la fila o el tooltip.
- **Do** escribir las cifras que cambian en JetBrains Mono tabular y hacerlas rodar dígito a dígito (600 ms, `cubic-bezier(.16, 1, .3, 1)`).
- **Do** etiquetar lo simulado en la propia interfaz («Demo», «VIRTUAL», «Simulada») y reservar «EN DIRECTO» para el sensor con el handshake correcto.
- **Do** separar capas por tono del marino y bordes de blanco roto al 10–18 %; sombras solo en lo que flota, con desplazamiento y desenfoque.
- **Do** mantener las esquinas en la familia del icono: 14 px en botones, 20 px en tarjetas, cápsulas en píldoras.
- **Do** dar al mapa todo el campo en el móvil y dejar el resto en la hoja inferior.

### Don't:
- **Don't** añadir colores fuera de los seis de la marca ni grises neutros.
- **Don't** usar el amarillo vial para nada que no sea la plaza física y su medidor: ni avisos, ni enlaces, ni decoración.
- **Don't** comunicar libre u ocupada solo con color.
- **Don't** pintar el medidor de distancia de verde o rojo: la distancia es un dato y la ocupación la decide el sensor.
- **Don't** cargar fuentes, librerías ni teselas desde un CDN o un servicio con clave: todo va en local.
- **Don't** caer en la plantilla genérica ni en la web municipal antigua: nada de rejillas de tarjetas con icono, gradientes, texto en degradado o cristal decorativo.
