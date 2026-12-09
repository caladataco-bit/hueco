# HUECO

Sensor IoT de bajo coste que detecta si una plaza de aparcamiento en la calle está libre u
ocupada y lo avisa en tiempo real, para que los conductores no den vueltas buscando sitio.
Proyecto de 1º de IGE en EDEM: Dani, Pablo Jordán, Nicolás Broseta y Antonio Sánchez.

Este repositorio contiene:

- **La web** (Python + FastAPI): mapa en vivo de Russafa, panel de administración, landing para
  ayuntamientos y modo pitch para el proyector.
- **El sketch del Arduino** en [`arduino/hueco/hueco.ino`](arduino/hueco/hueco.ino) (Uno + HC-SR04 + LED verde/rojo).

---

## 1. Instalación

Solo necesitas **Python 3.11 o superior** (recomendado: el último de python.org). No hace falta
Node ni ninguna otra herramienta: todo lo demás lo instala `run.py`.

### Mac

1. Descarga Python desde <https://www.python.org/downloads/> («macOS 64-bit universal2 installer») e instálalo.
2. Abre la app **Terminal** y ve a la carpeta del proyecto (escribe `cd `, arrastra la carpeta a la ventana y pulsa Enter).
3. Arranca:
   ```bash
   python3 run.py
   ```

Si macOS te pide instalar las «herramientas de desarrollo de la línea de comandos», acepta (solo hacen falta para git).

### Windows

1. Descarga Python desde <https://www.python.org/downloads/> e instálalo marcando **«Add python.exe to PATH»**.
2. Abre la carpeta del proyecto en el Explorador, haz clic derecho en un hueco vacío → **«Abrir en Terminal»**.
3. Arranca:
   ```bash
   py run.py
   ```

### Qué pasa la primera vez

`run.py` crea un entorno virtual en `.venv`, instala las dependencias, crea tu `.env` (con una
clave secreta aleatoria) y **te pide la contraseña del panel de administración**. Solo guarda su
hash, nunca la contraseña. Después abre el navegador en <http://127.0.0.1:8000>.

Las siguientes veces arranca directamente.

## 2. Uso diario

En Windows, cambia `python3` por `py` en todos los comandos.

| Comando | Para qué |
|---|---|
| `python3 run.py` | Arranca la web y abre el navegador |
| `python3 run.py --lan` | Además, la abre a los móviles de tu misma Wi-Fi (te dice la dirección) |
| `python3 run.py --puerto 8001` | Usa otro puerto si el 8000 está ocupado |
| `python3 run.py --no-abrir` | No abre el navegador |
| `python3 run.py password` | Cambia la contraseña del admin |
| `python3 run.py placa` | Busca el Arduino y prueba el protocolo (con la web cerrada) |
| `python3 run.py test` | Pasa los tests |

Para pararlo: **Ctrl+C** en la terminal.

## 3. Conectar el Arduino

### 3.1 Cargar el sketch (una sola vez)

1. Abre [`arduino/hueco/hueco.ino`](arduino/hueco/hueco.ino) con el IDE de Arduino.
2. **Herramientas → Placa → Arduino Uno** y, en **Herramientas → Puerto**, el de tu placa (ver 3.4).
3. Pulsa **Subir**. Al acabar, el LED verde se enciende (plaza libre).
4. **Cierra el Monitor Serie** si lo tenías abierto: solo un programa puede usar el puerto a la vez.

Montaje (el mismo que el sketch, y en `.env` por si cambia): TRIG → pin 8, ECHO → pin 9,
LED verde → pin 6, LED rojo → pin 4. A menos de 40 cm hay coche.

### 3.2 Comprobar que la placa contesta

Con la placa enchufada y la web **cerrada**:

```bash
python3 run.py placa
```

Lista los puertos, prueba el saludo `0` en los USB y hace una lectura. Si todo va bien, termina con
«✓ Todo bien: la web la encontrará sola en …». Para ver las lecturas en directo (pon la mano
encima del sensor y quítala):

```bash
python3 run.py placa --vigilar
```

### 3.3 Con la web

Arranca con `python3 run.py`: la web busca la placa sola (prueba el saludo en cada puerto USB, así
que no importa que tu Uno sea un clon y el puerto no se llame «Arduino»). En el mapa
(<http://127.0.0.1:8000/mapa>), la plaza HUE-000 (la del anillo amarillo, en el Carrer de Cadis) y la
tarjeta **Sensor físico** del panel dicen **EN DIRECTO**, y la plaza cambia en cuanto pasas la mano
por encima (a menos de 40 cm, ocupada). Si desenchufas la placa, pasa a la placa virtual (etiquetada **VIRTUAL**); al volver a
enchufarla, la web la encuentra en un par de segundos.

En el panel de administración (<http://127.0.0.1:8000/admin>, pestaña **Arduino**) se ve el puerto,
si el saludo ha ido bien, el log serie en directo (→ lo enviado, ← lo recibido), la distancia en
grande con la línea de 40 cm y la gráfica del último minuto. También hay botones para mandar `0`,
`1` y `2` y un campo para mandar cualquier carácter (por ejemplo `x` → `ERR Unknown`).

### 3.4 Cómo saber cuál es el puerto

No hace falta para que funcione (se detecta solo), pero sirve para el IDE y para `SERIAL_PUERTO`:

- **Mac**: en la Terminal, `ls /dev/cu.*`. Los clones con chip CH340 salen como
  `/dev/cu.usbserial-XXXX` o `/dev/cu.wchusbserialXXXX`; un Uno oficial, como `/dev/cu.usbmodemXXXX`.
  Desenchufa y vuelve a enchufar: el que aparece y desaparece es el tuyo.
- **Windows**: Administrador de dispositivos → **Puertos (COM y LPT)** → «USB-SERIAL CH340 (COM3)»
  o parecido. Si al enchufar no aparece ningún COM nuevo, falta el driver del chip CH340
  (descárgalo de la web del fabricante, WCH).
- **En cualquier sistema**: `python3 run.py placa` enseña todos los puertos.

### 3.5 «El puerto está ocupado»

Solo un programa puede usar el puerto a la vez. Cierra el **Monitor Serie** y el **Serial Plotter**
del IDE de Arduino (o el IDE entero) y cualquier otra ventana de HUECO. La web reintenta sola cada
pocos segundos: en cuanto lo sueltes, se conecta. Para **subir el sketch** con la web abierta, para
antes la web (Ctrl+C), sube el sketch y vuelve a arrancarla.

### 3.6 Sin placa: la placa virtual

Si no hay Arduino, la plaza HUE-000 la mueve una **placa virtual** que imita el sketch: mismo
protocolo y misma lógica, con coches que llegan y se van solos. Siempre sale marcada como
**VIRTUAL · datos simulados**, nunca como «en directo». Con `PLACA_MODO=real` en `.env` no se usa
nunca (sin placa, la plaza sale «sin dato»).

Para ensayar el pitch sin la placa está la **mano virtual**: en el panel (pestaña Arduino) o con la
tecla **M** en el modo pitch, la placa virtual «mide» 12 cm (tapada) o 200 cm (destapada), como si
pusieras la mano. «Coches automáticos» la devuelve a su ir y venir. Con el Arduino enchufado
desaparece: ahí se pone la mano de verdad.

### 3.7 Probar el modo pitch con la placa (antes del día 14)

1. Con la web cerrada, enchufa la placa y ejecuta `python3 run.py placa`: tiene que decir que la
   placa contesta `ACK;BOARD=HUECO` y dar distancias al pasar la mano.
2. Arranca con `python3 run.py --lan` (así el QR sirve a los móviles de la misma Wi-Fi) y entra en
   el panel: <http://127.0.0.1:8000/admin>.
3. Pulsa **Modo pitch · EN** (se abre en otra pestaña) y luego **P** para la pantalla completa.
4. La ficha de HUE-000 del tablero tiene que decir **LIVE** (en español, **EN DIRECTO**) y la nota de
   arriba a la derecha, «Demo: simulated spots, except the physical sensor HUE-000, live.».
5. Pon la mano a menos de 40 cm del sensor: en menos de un segundo sale la ficha grande con
   **TAKEN** y el plano vuela al Carrer de Cadis. Quita la mano: **FREE**. A los 8 s sin cambios la
   ficha se recoge sola (con **R** se queda fija).
6. Pulsa **0** justo antes de empezar, para que la cuenta de aparcamientos empiece en el pitch.

## 4. Qué funciona ahora

> Estado: **fase 6 de 6** (backend, simulador, conexión con el Arduino, mapa público, panel de administración, landing y modo pitch).

- <http://127.0.0.1:8000> · **la landing para ayuntamientos**, con el formulario «Solicita un piloto» (ver abajo).
- <http://127.0.0.1:8000/mapa> · **«Encuentra hueco»**, el mapa público en vivo de Russafa (ver abajo).
- <http://127.0.0.1:8000/admin> · **panel de administración**, con contraseña (ver abajo).
- <http://127.0.0.1:8000/admin/pitch?lang=en> · **modo pitch** para el proyector, desde el panel (ver abajo).
- <http://127.0.0.1:8000/api/docs> · documentación interactiva de la API (puedes probar cada llamada).
- API: `/api/plazas`, `/api/resumen`, `/api/barrio`, `/api/estado`, `/api/placa`, `/api/calles` (plano de calles).
  Tiempo real: WebSocket `/ws`.
- `/marca/…` · el kit de marca: logo e icono en SVG (para fondo claro y oscuro), favicon e icono de app.

### La landing para ayuntamientos

La portada de la web (`/`, en español o inglés con el selector ES/EN o `?lang=en`) es un expediente
técnico: portada, índice y siete apartados numerados.

- **Portada**: una fila de plazas ocupadas en la que un coche se va y la plaza se queda con el punto
  verde (el icono de HUECO). Se repite con el botón de la flecha circular. Debajo, Russafa en directo
  (con su etiqueta de demo si no hay placa).
- **01 El problema**: foto de un aparcamiento con «Sin HUECO / Con HUECO» y las cifras del problema
  (estimación propia del equipo, con los km y el CO₂ por km de la fórmula del apartado 05).
- **02 Cómo funciona**: «Aparca un coche» recorre sensor → servidor → móvil con los mensajes reales
  del protocolo (`2` → `OCUPADA:1`, `1` → `DIST_CM:18`). Es una ilustración: no toca la placa.
- **03 El producto**: ficha técnica del prototipo y hueco para la foto de la carcasa.
- **04 Sin cámaras ni obras**: comparativa con cámaras y sensores enterrados.
- **05 ODS 11 y 13**: la fórmula del CO₂ evitado, sin cifras inventadas.
- **06 El equipo**.
- **07 Solicita un piloto**: el formulario.

Lo que falta por poner sale marcado en la propia página como `[PENDIENTE: …]` o `[FOTO: …]`. Todo
está en `app/i18n.py` (español e inglés):
- Equipo: roles y fotos.
- Foto o render de la carcasa.
- Vueltas evitadas de la fórmula del CO₂: se medirán en el piloto.
- Nombre del fotógrafo de Pexels.

Decidido por el equipo el 9 de diciembre de 2026 (también en `app/i18n.py`):
- Cifras del problema: unos 150.000 vehículos al día buscan aparcamiento en València. Es una
  estimación propia del equipo y la página lo dice. Los km por búsqueda y el CO₂ por km son los de
  la fórmula (`app/kpis.py`): ≈ 0,8 km y ≈ 19 t de CO₂ al día. Un test comprueba que cuadran.
- Precio: 150 € por plaza (sensor e instalación) y 3 € al mes por plaza. Gratis para el conductor.
- Piloto tipo: 50 plazas durante 12 meses, 9.300 € sin IVA el primer año (cabe en un contrato menor).
- Conexión del producto final: NB-IoT.

**El formulario** guarda la solicitud en la base de datos (`POST /piloto`). Al momento aparece en
la pestaña **Leads** del panel, con un aviso si el panel está abierto. Funciona también sin
JavaScript. Defensas:
- Solo acepta envíos desde la propia web.
- Lleva una trampa para robots: un campo oculto que, si llega relleno, no se guarda.
- Admite como mucho 10 solicitudes cada 10 minutos por IP y 100 por hora en total. Los envíos con
  errores no cuentan.

Para probarlo: rellena el formulario en <http://127.0.0.1:8000/#piloto> y mira la pestaña Leads de
<http://127.0.0.1:8000/admin>.

La foto del aparcamiento es de Pexels; su procedencia y cómo se ha recortado están en
`app/static/img/LEEME.md`.

### El mapa «Encuentra hueco»

- Cuántas plazas hay libres ahora, el tablero **Libres por calle** (primero las más cercanas al Mercat
  de Russafa) y el mapa con cada plaza: círculo verde = libre, cuadrado rojo = ocupada, cuadrado
  hueco = sin dato.
- **«Llévame a la más cercana»** pide tu ubicación (solo al pulsarlo), elige la plaza libre más
  cercana y te da la ruta en Google Maps. Sin ubicación, o si estás fuera de Russafa, sale desde el
  Mercat de Russafa y lo dice. Si la plaza se ocupa mientras vas, queda tachada y te ofrece la siguiente.
- Aviso (y sonido, si lo activas) cuando se libera una plaza a menos de 250 m.
- En español e inglés: botón ES/EN arriba o `?lang=en` (se recuerda).
- En el móvil, el panel es una hoja que se arrastra desde abajo; en escritorio y en el proyector,
  una columna con el QR.
- Funciona sin Internet: el plano de calles es propio (de OpenStreetMap) y las librerías y fuentes
  van en `app/static/vendor/`.

### El panel de administración

Entra en <http://127.0.0.1:8000/admin> con la contraseña que pusiste la primera vez que arrancaste
`run.py` (se cambia con `python3 run.py password`). En `.env` solo se guarda su hash; la sesión dura
12 horas y «Salir» la cierra. El plano de Russafa es la mesa de trabajo: cada pestaña le cambia lo
que enseña.

- **Resumen**: ocupación de ahora, sensores con señal, rotación, tiempo medio ocupada y el mapa de
  calor de ocupación por día y hora. Abajo, **exportar a CSV** el historial de eventos (eliges los
  días) y los leads; se abren bien con Excel.
- **Arduino**: la placa en directo (ver 3.3). El plano vuela a HUE-000. Con la placa virtual,
  **Mano virtual** tapa o destapa el sensor para ensayar (ver 3.6).
- **Plazas**: lista y ficha de cada sensor (calle, coordenadas, estado, batería y carga solar
  simuladas, último dato). **Alta**: pulsa «Añadir sensor» y haz clic en el plano, sobre una calle;
  la calle sale sola. También edición y baja.
- **Simulador**: pausar o seguir, velocidad (×1, ×5, ×15, ×60, ×240 u otra), forzar la hora punta, ocupar o liberar
  plazas a mano y **Reset demo**, que deja las plazas simuladas como recién arrancadas y rehace el
  historial.
- **Alertas**: avisa si un sensor lleva más de X minutos sin dar señal (por defecto 5; se cambia ahí
  mismo). Para probarlo, elige una plaza simulada y pulsa «Simular fallo». Si el portátil se duerme,
  al despertar no salta ninguna alerta falsa: el silencio se cuenta desde que vuelve.
- **Leads**: ayuntamientos que piden un piloto, con estado (nuevo, contactado, reunión, cerrado) y
  notas que se guardan solas. Llegan solos desde el formulario de la landing (con un aviso en el
  panel) y también se pueden añadir a mano.

Todo lo que sale de plazas simuladas lleva la etiqueta **Simulado**, también la cifra grande de
ocupación. Sin Arduino, la placa sale como **VIRTUAL** y sus datos no cuentan como reales.

### El modo pitch (proyector)

Desde el panel, **Modo pitch · EN** abre la vista para el proyector (en inglés; con **L** se pasa al
español). A la izquierda, el tablero:
- las **plazas libres** ahora (Simulado);
- los **minutos ahorrados** y el **CO₂ evitado** (Estimado);
- la ficha de HUE-000 y el QR del mapa.

A la derecha, el plano de Russafa. Cuando HUE-000 cambia, su ficha sale en grande y el plano vuela
hasta ella. Todo se maneja con el teclado:

| Tecla | Qué hace |
|---|---|
| **P** | Pantalla completa |
| **F** | Enseña las fórmulas de los minutos y del CO₂ (también al pasar el ratón) |
| **Q** | El QR del mapa en grande, para que el público lo abra |
| **Z** | Zoom automático a HUE-000 cuando cambia (encendido por defecto) |
| **R** | Deja la ficha de HUE-000 fija en grande |
| **0** | Vuelve a contar los aparcamientos desde ahora |
| **M** | Mano virtual (solo con la placa virtual, para ensayar) |
| **L** | Cambia de idioma |
| **?** | Los atajos · **Esc** cierra lo que esté abierto |

Al mover el ratón salen los mismos controles abajo; a los 3 s se esconden, con el cursor.

**Cifras honestas.** Los minutos y el CO₂ son **estimaciones**: salen de los aparcamientos de la
demo desde que empieza la cuenta y de tres supuestos, **cada uno con su fuente**. Están en
[`app/kpis.py`](app/kpis.py), con el detalle de dónde sale cada número, y se eligieron a la baja:

| Supuesto | Valor | De dónde sale |
|---|---|---|
| Minutos por vuelta | 3,57 min | Media europea: 26 observaciones de 6 estudios en Zúrich, Lyon y Turnhout (tabla 2). Kehlbacher et al. (DLR y TU Berlin), [*Estimating Parking Search Times for Transport Modelling in Europe*](https://transp-or.epfl.ch/heart/2025/abstracts/hEART_2025_shortpaper_64.pdf), hEART 2025 |
| Km por vuelta | 0,8 km | Media milla por búsqueda en 240 búsquedas en Westwood Village, Los Ángeles (3,3 min de media). Shoup, [*Cruising for Parking*](https://escholarship.org/uc/item/6sn7s1x2), ACCESS n.º 30, 2007 |
| g de CO₂ por km | 157 g/km | Turismo diésel, año 2025: el más bajo (gasolina: 182). Es la media del parque: buscando sitio a poca velocidad se emite más. MITECO, [*Factores de emisión 2007-2025*](https://www.miteco.gob.es/es/cambio-climatico/temas/registro-huella.html), versión 6 (mayo de 2026) |

La fórmula y la fuente de cada supuesto se ven al pasar por la cifra o con **F**. Si se vacía uno
(`Supuesto(None)`), el tablero no da cifra: dice «Falta un supuesto» y la fórmula enseña
`[PENDIENTE: …]`. La fórmula del CO₂ de la landing usa los mismos.

### Abrirlo en los móviles (QR)

1. Arranca con `python3 run.py --lan` y conecta los móviles a la **misma Wi-Fi** que el ordenador.
2. Escanea el QR del panel: ya apunta a la dirección de la Wi-Fi. Si abres el mapa como
   `localhost`, el QR avisa de que ese enlace solo sirve en tu ordenador.
3. Por `http://` en la Wi-Fi, los móviles **no dejan compartir la ubicación** (los navegadores lo
   exigen por HTTPS), así que «Llévame» sale desde el Mercat. Para usar la ubicación real hace
   falta una dirección `https://` (por ejemplo, un túnel): ponla en `URL_PUBLICA` dentro de `.env`
   y el QR la usará.

### Datos reales y simulados

- **HUE-000** es la plaza del Arduino (Carrer de Cadis, junto al Mercat de Russafa). Su estado
  **solo** lo decide la placa (respuesta `OCUPADA`); la distancia se enseña solo como dato. Solo
  dice «en directo» si la placa ha contestado `ACK;BOARD=HUECO` al saludo.
- Las otras **47 plazas son simuladas**, sobre calles reales de Russafa. El modelo está explicado
  en [`app/simulador.py`](app/simulador.py) y sus números son inventados para la demo.
- Al arrancar se genera un **historial sintético** de 14 días para las gráficas. Está marcado
  como simulado (origen `historico`) y se rehace solo si tiene más de 6 horas.

## 5. Configuración (`.env`)

`run.py` crea `.env` a partir de [`.env.example`](.env.example), donde está todo comentado. Lo más útil:

| Variable | Por defecto | Qué hace |
|---|---|---|
| `PLACA_MODO` | `auto` | `auto`: la placa real si está; si no, la virtual · `real` · `virtual` |
| `SERIAL_PUERTO` | *(vacío)* | Puerto del Arduino. Vacío = lo busca solo |
| `SERIAL_ESPERA_RESET_S` | `2.0` | Espera tras abrir el puerto (el Uno se reinicia) |
| `POLLING_MS` | `500` | Cada cuánto se pregunta a la placa |
| `UMBRAL_CM` | `40` | Solo para dibujar la línea de la gráfica (el umbral real está en el sketch) |
| `SIM_VELOCIDAD` | `15` | Lo rápido que va la simulación (1 = tiempo real) |
| `ALERTA_SIN_DATOS_MIN` | `5` | Minutos sin señal para que salte una alerta (luego se cambia en el panel) |
| `ADMIN_PASSWORD_HASH`, `SECRET_KEY` | *(los pone `run.py`)* | Hash de la contraseña del admin y clave de las sesiones. No los escribas a mano: usa `python3 run.py password` |
| `URL_PUBLICA` | *(vacío)* | Dirección pública del QR del mapa (p. ej. un túnel `https://`). Vacía = la de la Wi-Fi con `--lan` |

Nunca subas `.env` a git: ya está en `.gitignore`.

## 6. Estructura

```
arduino/hueco/hueco.ino   sketch del Arduino (entrega de clase: no se toca)
app/
  main.py                 arranque de la web y tareas de fondo
  config.py               configuración (.env)
  models.py, db.py        tablas y conexión a SQLite
  estado.py               único sitio que cambia el estado de una plaza
  arduino/                conexión con la placa
    protocolo.py          el «idioma» del sketch (parser puro, con tests)
    puertos.py            qué puertos pueden ser la placa y cómo abrirlos
    canal.py              un comando cada vez, esperando su respuesta
    conexion.py           el hilo dueño del puerto: búsqueda, sondeo, desenchufes
    placa_virtual.py      imita el sketch cuando no hay placa
    servicio.py           puente entre la conexión y la web
    diagnostico.py        lo que hace «python3 run.py placa»
  simulador.py            plazas simuladas e historial sintético
  tareas.py               tareas de fondo: latidos de los sensores y revisión de alertas
  tiempo_real.py          WebSocket
  sesion.py               sesión del admin (contraseña hasheada, cookie firmada)
  alertas.py              alertas por sensores sin señal
  estadisticas.py         mapa de calor, rotación y tiempo medio (del historial sintético)
  kpis.py                 KPIs estimados del modo pitch y sus supuestos (con fuente; vacíos = [PENDIENTE])
  leads.py, exportar.py   leads de ayuntamientos (y la validación del formulario de la landing) y CSV
  panel.py                fotos del estado para el tiempo real y el reset de la demo
  rutas/                  API, WebSocket, páginas y QR (admin.py y admin_api.py: el panel)
  i18n.py                 textos de la web en español e inglés
  plantillas.py           Jinja y el filtro que marca los [PENDIENTE: …]
  templates/              HTML (base.html común, landing.html, mapa.html, admin.html, admin_entrar.html y pitch.html)
  static/css/             hueco.css (sistema visual común), plano.css (el plano), landing.css, mapa.css, admin.css y pitch.css
  static/js/              tiempo-real.js (WebSocket con reconexión), comun.js (piezas comunes), landing.js, mapa.js, admin.js y pitch.js
  static/img/             la foto de la landing y su procedencia (LEEME.md)
  static/vendor/          Leaflet, Alpine.js y fuentes, en local (sin CDN)
assets/brand/             logo e icono (PNG originales y redibujo en SVG), favicon
data/russafa.json         plazas sobre calles reales (generadas desde OpenStreetMap)
data/russafa_calles.geojson  plano de calles que dibuja el mapa (mismo origen)
scripts/generar_plazas.py cómo se generaron las plazas y el plano
tests/                    pytest
DESIGN.md                 sistema visual: colores, tipografía y componentes
PRODUCT.md                para quién es la web y qué promete
run.py                    el comando único
```

## 7. Problemas frecuentes

- **«El puerto 8000 está ocupado»**: ya tienes HUECO abierto en otra terminal. Ciérralo, o arranca con `--puerto 8001`.
- **«python3: command not found»** (Mac) o **«py no se reconoce»** (Windows): falta Python o no está en el PATH. Reinstálalo desde python.org (en Windows, marcando «Add python.exe to PATH») y abre una terminal nueva.
- **Empezar de cero con los datos**: para la web, borra `data/hueco.db` y vuelve a arrancar. Las plazas y el historial se regeneran solos.
- **Olvidé la contraseña del admin**: `python3 run.py password`.
- **La placa no contesta al saludo**: comprueba que tiene cargado `hueco.ino` y que el Monitor
  Serie está cerrado. Si tu placa tarda en arrancar, sube `SERIAL_ESPERA_RESET_S` a 3 o 4 en `.env`.
- **No aparece ningún puerto USB**: prueba otro cable (algunos solo cargan, no llevan datos) y otro
  puerto USB del ordenador. En Windows, instala el driver del CH340.

## Créditos

Datos del mapa © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), licencia ODbL.
Foto del aparcamiento de la landing: Djimmer Koster en [Pexels](https://www.pexels.com/photo/aerial-night-view-of-urban-parking-lot-29206202/) (licencia de Pexels; detalles en `app/static/img/LEEME.md`).
Tipografías Poppins, Inter y JetBrains Mono (SIL Open Font License). Leaflet (BSD-2-Clause) y Alpine.js (MIT).
