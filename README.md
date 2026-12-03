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
| `python3 run.py test` | Pasa los tests |

Para pararlo: **Ctrl+C** en la terminal.

## 3. Qué funciona ahora

> Estado: **fase 1 de 6** (backend, simulador y base de datos).

- <http://127.0.0.1:8000> · página provisional con los contadores en directo: cambian solos, sin recargar.
- <http://127.0.0.1:8000/api/docs> · documentación interactiva de la API (puedes probar cada llamada).
- API: `/api/plazas`, `/api/resumen`, `/api/barrio`, `/api/estado`. Tiempo real: WebSocket `/ws`.

### Datos reales y simulados

- **HUE-000** es la plaza del Arduino (Carrer de Cadis, junto al Mercat de Russafa). Su estado
  **solo** lo decide la placa. Mientras no haya placa, aparece «sin dato».
- Las otras **47 plazas son simuladas**, sobre calles reales de Russafa. El modelo está explicado
  en [`app/simulador.py`](app/simulador.py) y sus números son inventados para la demo.
- Al arrancar se genera un **historial sintético** de 14 días para las gráficas. Está marcado
  como simulado (origen `historico`) y se rehace solo si tiene más de 6 horas.

## 4. Configuración (`.env`)

`run.py` crea `.env` a partir de [`.env.example`](.env.example), donde está todo comentado. Lo más útil:

| Variable | Por defecto | Qué hace |
|---|---|---|
| `SERIAL_PUERTO` | *(vacío)* | Puerto del Arduino. Vacío = lo busca solo |
| `POLLING_MS` | `500` | Cada cuánto se pregunta a la placa |
| `UMBRAL_CM` | `40` | Solo para dibujar la línea de la gráfica (el umbral real está en el sketch) |
| `SIM_VELOCIDAD` | `15` | Lo rápido que va la simulación (1 = tiempo real) |
| `URL_PUBLICA` | *(vacío)* | Dirección que codifica el QR del mapa |

Nunca subas `.env` a git: ya está en `.gitignore`.

## 5. Estructura

```
arduino/hueco/hueco.ino   sketch del Arduino (entrega de clase: no se toca)
app/
  main.py                 arranque de la web y tareas de fondo
  config.py               configuración (.env)
  models.py, db.py        tablas y conexión a SQLite
  estado.py               único sitio que cambia el estado de una plaza
  simulador.py            plazas simuladas e historial sintético
  tiempo_real.py          WebSocket
  rutas/                  API, WebSocket y páginas
  templates/, static/     HTML, CSS, JS
data/russafa.json         plazas sobre calles reales (generadas desde OpenStreetMap)
scripts/generar_plazas.py cómo se generaron esas plazas
tests/                    pytest
run.py                    el comando único
```

## 6. Problemas frecuentes

- **«El puerto 8000 está ocupado»**: ya tienes HUECO abierto en otra terminal. Ciérralo, o arranca con `--puerto 8001`.
- **«python3: command not found»** (Mac) o **«py no se reconoce»** (Windows): falta Python o no está en el PATH. Reinstálalo desde python.org (en Windows, marcando «Add python.exe to PATH») y abre una terminal nueva.
- **Empezar de cero con los datos**: para la web, borra `data/hueco.db` y vuelve a arrancar. Las plazas y el historial se regeneran solos.
- **Olvidé la contraseña del admin**: `python3 run.py password`.

## Créditos

Datos del mapa © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), licencia ODbL.
