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
que no importa que tu Uno sea un clon y el puerto no se llame «Arduino»). En la página de inicio,
el bloque **Plaza del Arduino (HUE-000)** dice **EN DIRECTO** y cambia en cuanto pasas la mano por
encima. Si desenchufas la placa, pasa a la placa virtual (etiquetada **VIRTUAL**); al volver a
enchufarla, la web la encuentra en un par de segundos.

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

## 4. Qué funciona ahora

> Estado: **fase 2 de 6** (backend, simulador, base de datos y conexión con el Arduino).

- <http://127.0.0.1:8000> · página provisional: contadores en directo y la plaza del Arduino.
- <http://127.0.0.1:8000/api/docs> · documentación interactiva de la API (puedes probar cada llamada).
- API: `/api/plazas`, `/api/resumen`, `/api/barrio`, `/api/estado`, `/api/placa`. Tiempo real: WebSocket `/ws`.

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
| `URL_PUBLICA` | *(vacío)* | Dirección que codifica el QR del mapa |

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
  tiempo_real.py          WebSocket
  rutas/                  API, WebSocket y páginas
  templates/, static/     HTML, CSS, JS
data/russafa.json         plazas sobre calles reales (generadas desde OpenStreetMap)
scripts/generar_plazas.py cómo se generaron esas plazas
tests/                    pytest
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
