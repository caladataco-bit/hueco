---
version: 1
slug: "app-templates-admin-html"
primary_target: "app/templates/admin.html"
related_targets: ["app/templates/admin_entrar.html","app/static/js/admin.js","app/static/css/admin.css"]
---

# Panel de administración

- Scope: rutas `/admin` (plantilla `app/templates/admin.html`) y `/admin/entrar` (`admin_entrar.html`). Visitor mode: **Operate**. El modo pitch (fase 6) saldrá de aquí, en su propia superficie.
- Audience and job: Dani y el equipo, en el portátil (preparando y durante la demo) y alguna vez en el móvil. Saber en un vistazo si la placa está en directo y si algo falla; probar el sensor; mover el simulador; atender a los ayuntamientos.
- Task: ocupación ahora, mapa de calor por hora, rotación, tiempo medio, sensores con y sin señal; alta/baja/edición de sensores (alta con clic en el plano); panel del Arduino (conexión, log serie, comandos 0/1/2 y uno libre, DIST_CM grande con la línea de 40 cm y gráfica de 60 s); simulador (pausa, velocidad, hora punta, ocupar/liberar a mano, reset demo); alertas por sensores mudos más de X min; leads con estado y notas; CSV de históricos y leads.
- Content and proof: historial sintético de 14 días (siempre etiquetado como simulado); HUE-000 decide su ocupación en el Arduino; los leads son datos reales (nunca se inventan).
- Constraints: sistema de DESIGN.md sin colores nuevos; sin CDN ni librerías nuevas (gráficas en SVG propio); contraseña hasheada en `.env`; AA, teclado, nunca solo color, `prefers-reduced-motion`.
- Memorable moment: Dani pone la mano sobre el sensor y, en el mismo instante, la cifra grande rueda, la aguja cruza la línea amarilla de 40 cm, la gráfica cae y la plaza HUE-000 del plano pasa de punto verde a bloque rojo.
- Open: ninguna.

## Direction contract

THESIS: El panel es el mismo plano de Russafa visto desde la sala de operaciones: el mapa es la mesa de trabajo y cada pestaña le cambia la lente (Arduino vuela a HUE-000, Alertas deja encendidos solo los sensores mudos, Plazas pone la mira para colocar uno nuevo). Rechaza el admin de plantilla: barra lateral, rejilla de tarjetas KPI y tablas a pantalla completa sin mapa.

OWN-WORLD: El de DESIGN.md sin añadidos: marinos en capas con bordes finos de blanco roto; verde solo libre, rojo solo ocupada, amarillo vial solo HUE-000 y la línea de 40 cm; Poppins en títulos, Inter en texto, cifras JetBrains Mono que ruedan; filas separadas por la U de la plaza; consola serie en Mono con flechas (→ enviado, ← recibido), nunca colores, para la dirección.

STORY: Dani entra con su contraseña, ve si la placa está en directo y si algo falla, prueba el sensor con la mano, prepara la demo con el simulador y responde a los ayuntamientos que piden piloto.

FIRST VIEWPORT: Escritorio 1440: barra de 64 px (logotipo + «Panel», píldoras de placa, simulador y alertas, Salir); raíl de pestañas de 76 px con iconos SVG y rótulo; dock de 420 px con la pestaña activa (Resumen: ocupación ahora en Mono 56 px con barra libre/ocupada/sin dato, sensores con señal, rotación, tiempo medio, mapa de calor 7×24); el plano llena el resto, con el inspector de la plaza elegida flotando arriba a la derecha. Móvil: barra, plano de 42 vh, pestañas en fila desplazable y el dock debajo.

FORM: «Mapa como mesa de trabajo», posición 3 de mi lista ordenada; semilla 77478014 (repartidas 3, 1, 2; manda la 3). Sin ronda de elección: Dani dio luz verde («Sí, fase 4») y el encargo detalla cada pieza, así que se construye la asignada. Code-led: no hay generación de imágenes.
- Gesto propio: la pestaña cambia la lente del mapa; la mano sobre el sensor mueve a la vez cifra, aguja, gráfica y punto del plano.

FINISH: revisión final hecha en línea (sin subagentes) sobre admin-desktop.png, admin-mobile.png y admin-arduino.png → «disposition: fix» con 4 arreglos: etiqueta «Simulado» y composición en la ocupación de ahora y en sensores con señal; píldora de alertas en el móvil cuando hay alguna abierta; chevron dibujado en los desplegables; DESIGN.md con el panel. Verdict sobre esos 4 arreglos: resueltos los 4, sin regresiones → «disposition: ship» (solo cubre esos arreglos). DESIGN.md y .impeccable/design.json actualizados (rampa de calor, botón claro, segmentos, desplegables, panel y The Lens Rule). Sin rásteres nuevos.
