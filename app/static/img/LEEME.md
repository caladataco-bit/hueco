# Imágenes de la web: de dónde sale cada una

## `aparcamiento-noche-1600.jpg` y `aparcamiento-noche-900.jpg`

Foto cenital de un aparcamiento de noche. Se usa en el apartado 01 de la landing («El problema»).

| | |
|---|---|
| Origen | Pexels, foto 29206202 «Aerial night view of urban parking lot» |
| Página | https://www.pexels.com/photo/aerial-night-view-of-urban-parking-lot-29206202/ |
| Archivo descargado | `https://images.pexels.com/photos/29206202/pexels-photo-29206202.jpeg` (2400 × 4265 px, 1,4 MB), el 4 de diciembre de 2026 |
| Licencia | [Licencia de Pexels](https://www.pexels.com/license/): uso gratuito, se puede modificar, no exige atribución. No permite vender copias sin modificar, revenderla en otros bancos de imágenes ni dar a entender que alguien que sale en la foto respalda el producto. |
| Autor | Djimmer Koster. Sale en el nombre del archivo que Dani descargó de Pexels el 3 de diciembre de 2026 (`pexels-djimmer-koster-909614619-29206202.jpg`, 4371 × 7767 px). Conviene mirar en la página de la foto que el nombre se escribe así. |
| Crédito en la web | Pie de página: «Foto del aparcamiento: Djimmer Koster en Pexels», con enlace a la página de la foto, y el pie de la figura del apartado 01. |

**Procesado** (con `sips`, en macOS):

1. Recorte de una franja horizontal de la foto vertical: filas 1500 a 3100 → 2400 × 1600 px (3:2).
2. Escala de grises (perfil «Generic Gray Gamma 2.2») y vuelta a sRGB.
3. Dos tamaños en JPEG: 1600 × 1066 (243 KB) y 900 × 600 (79 KB). La página elige con `srcset`.

La capa azul marino y las marcas de plazas (verde = libre, rojo = ocupada) se pintan encima con
CSS y SVG: la foto no las lleva. **Esas marcas son de ejemplo**, no datos de ese aparcamiento, y la
página lo dice en el pie de la figura.

Si la cambias por otra foto, mide de nuevo dónde caen las plazas (`PLAZAS_FOTO` en
`app/rutas/publico.py`, en % del ancho y del alto) y actualiza esta ficha.

## Fotos que no se usan

Dani descargó otras cuatro fotos de Pexels (una calle con coches aparcados vista desde arriba, plazas
numeradas, un aparcamiento con árboles y una explanada de coches nuevos). No están en el proyecto: el
modo pitch no necesita foto (el QR grande va sobre el plano en vivo) y la landing ya tiene la suya.
