# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Conductores en Russafa (València)**: móvil en una mano, en la calle o a punto de arrancar. Quieren saber en segundos dónde hay una plaza libre y cómo llegar, sin dar vueltas.
- **Ayuntamientos** (técnicos y responsables de movilidad, empezando por València): evalúan un piloto. Necesitan datos fiables, explicados con honestidad, y un trato serio.
- **Jurado y público de la presentación final** del IoT Challenge de EDEM (14 de diciembre de 2026, pitch en inglés): ven la web en el proyector y la abren en su móvil con un QR. Las dos pantallas importan por igual.
- **El equipo** (Dani, Pablo Jordán, Nicolás Broseta, Antonio Sánchez): maneja el panel de administración y la demo con el Arduino.

## Product Purpose

HUECO es un sensor IoT de bajo coste para plazas de aparcamiento en la calle. Detecta si la plaza está libre u ocupada y lo avisa en tiempo real, para que los conductores no den vueltas buscando sitio (menos tráfico, menos emisiones: ODS 11 y 13). Se vende a ayuntamientos. Éxito: un conductor encuentra plaza a la primera y un ayuntamiento quiere probarlo.

## Positioning

Sin cámaras ni obras: un sensor por plaza, en el suelo, dentro de una carcasa plana tipo bache impresa en 3D (idea: alimentación solar). La ocupación la decide el propio sensor; la web solo la cuenta. Proyecto de estudiantes de 1º de IGE en EDEM, con prototipo físico funcionando (Arduino Uno + HC-SR04 + LED verde/rojo).

## Operating Context

- Mapa público «Encuentra hueco» en el móvil (exterior, luz de día, prisa) y en el proyector de la presentación.
- Demo en directo: la plaza física HUE-000 está conectada a un Arduino por USB; el resto de plazas de Russafa son simuladas.
- Panel de administración para el equipo; modo pitch para el proyector; landing para ayuntamientos con formulario de piloto.
- Tiene que funcionar el día de la presentación aunque falle Internet o la placa: librerías y fuentes locales, placa virtual etiquetada.

## Capabilities and Constraints

- 48 plazas sobre calles reales de Russafa (OpenStreetMap): 47 simuladas y 1 física (HUE-000, Carrer de Cadis).
- Tiempo real por WebSocket; historial sintético de 14 días (marcado como simulado).
- Bilingüe ES/EN (el pitch es en inglés).
- Stack fijado: FastAPI + Jinja + Alpine.js + Leaflet, con las gráficas en SVG/CSS propio (el encargo decía «Chart.js o similar»), sin Node ni compilación; dependencias en `app/static/vendor/`.
- Sin Arduino entra la placa virtual, siempre etiquetada «VIRTUAL»/«simulado»; la plaza física solo dice «EN DIRECTO» con el handshake OK.

## Brand Commitments

Respuesta de Dani (vinculante, literal):

> Ya tenemos logo: está en assets/brand/ (icono_hueco.png y logo_hueco_claro.png). Respétalo tal cual:
> - Icono: una U blanca dentro de un cuadrado redondeado azul marino, con un punto verde dentro (una plaza vista desde arriba con un coche/estado libre).
> - Logotipo: "HUECO" en una sans geométrica muy gruesa (parece Poppins Bold) y la O con un punto verde en el centro.
> - Eslogan: "APARCA A LA PRIMERA", en mayúsculas, gris, con mucho espaciado entre letras.
> Redibuja el icono y el logotipo como SVG limpios a partir de los PNG (los bordes del PNG están un poco dentados). Haz también versiones para fondo oscuro (U y letras blancas) y un favicon.
> Colores: saca los valores exactos de los PNG. A ojo son: azul marino ~#111B2C (base de la web y de los fondos oscuros), verde ~#18C272 (plaza libre), blanco roto ~#F5F5F3 y gris del eslogan. Añade un rojo para "ocupada" que combine con ese verde (~#EF4444) y, si hace falta, un acento amarillo de marca vial solo para detalles. Nada más de colores.
> Tipografía: Poppins para los títulos (como el logo), Inter para el texto y JetBrains Mono para los números.
> Estilo: clean, moderno y minimalista, tipo Linear, Vercel o la app de Tesla. Mucho aire, tarjetas oscuras con bordes finos y esquinas redondeadas como el icono, y animaciones sutiles. Libre/ocupada como puntos con halo que "laten", igual que el punto del logo. Motivo gráfico: las líneas de las plazas vistas desde arriba (la forma de U del icono).
> Fotos: vistas aéreas cenitales de aparcamientos, desaturadas y con capa azul marino encima para que resalten los puntos verdes y rojos. Usa de momento esta: https://www.pexels.com/photo/aerial-night-view-of-urban-parking-lot-29206202/ y deja huecos marcados [FOTO: ...] para la foto de nuestra carcasa impresa en 3D.

- Colores medidos en los PNG: azul marino `#0F1B2D`, verde `#16C172`, blanco roto `#F6F7F4`, gris del eslogan `#4C5667`.
- Voz: cercana con los conductores, seria con los ayuntamientos.
- Evitar: plantilla genérica, aspecto poco serio, web municipal antigua, mapa incómodo en el móvil.

## Evidence on Hand

- Logo e icono originales: `assets/brand/icono_hueco.png`, `assets/brand/logo_hueco_claro.png`.
- Prototipo físico y sketch: `arduino/hueco/hueco.ino` (entrega de clase, no se modifica).
- Renders de la carcasa en el ordenador de Dani (fuera del repo); en la web van huecos `[FOTO: …]`.
- No hay todavía: fotos y roles del equipo. Van como `[PENDIENTE: …]`; nunca se inventan.
- Decidido por el equipo (9-dic-2026): precio (150 € por plaza más 3 € al mes), piloto tipo (50 plazas, 12 meses, 9.300 € sin IVA) y NB-IoT en el producto final. Las cifras del problema son una estimación propia del equipo (150.000 vehículos al día en València), marcada como tal en la página, con los km y el CO₂ por km de los KPIs.
- Los supuestos de los KPIs estimados (minutos y km por vuelta, g de CO₂ por km) ya llevan su fuente, comprobada en el original (`app/kpis.py`).

## Product Principles

1. La ocupación la decide el sensor; la web nunca la recalcula.
2. Lo simulado se dice: cada dato no real lleva su etiqueta, y los KPIs estimados enseñan su fórmula.
3. Segundos, no minutos: de un vistazo, dónde hay hueco y cómo llegar.
4. Nunca se rompe en directo: sin placa, sin Internet o con un móvil lento, sigue funcionando y lo explica.
5. Dos voces y un solo sistema: cercana en la calle, seria en el ayuntamiento.

## Accessibility & Inclusion

- Contraste WCAG AA como mínimo, también en el proyector.
- Libre/ocupada nunca solo por color: forma y texto además del verde/rojo.
- Todo se maneja con teclado; respeta `prefers-reduced-motion`.
