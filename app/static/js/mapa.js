/* Mapa público «Encuentra hueco».
   El mapa (Leaflet) dice dónde; el panel ordena las calles por cercanía, como la pantalla de una
   parada de bus: las filas no saltan, solo cambian sus cifras. Los datos llegan por WebSocket.
   Libre u ocupada lo decide cada sensor (en la plaza física, el Arduino): aquí solo se pinta. */
(function () {
  "use strict";

  const config = JSON.parse(document.getElementById("config-mapa").textContent);
  const t = config.t;
  const MERCAT = { ...config.barrio.punto_partida, tipo: "mercat" };
  const LEJOS_M = 2000;        // más lejos del barrio que esto, se calcula desde el Mercat
  const AVISO_RADIO_M = 250;   // «se acaba de liberar una plaza» solo si está cerca
  const AVISO_PAUSA_MS = 20000;
  const AVISO_DURA_MS = 6000;

  // ---------- Utilidades ----------
  function metros(a, b) {
    // Distancia en línea recta (fórmula del haversine)
    const rad = Math.PI / 180;
    const dLat = (b.lat - a.lat) * rad;
    const dLng = (b.lng - a.lng) * rad;
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLng / 2) ** 2;
    return 2 * 6371000 * Math.asin(Math.sqrt(h));
  }

  const decimales = new Intl.NumberFormat(config.lang, { maximumFractionDigits: 1 });
  const reglasPlural = new Intl.PluralRules(config.lang);
  const relativo = new Intl.RelativeTimeFormat(config.lang, { numeric: "auto", style: "short" });

  function rellenar(plantilla, valores) {
    return plantilla.replace(/\{(\w+)\}/g, (_, clave) => valores[clave] ?? "");
  }
  function plural(n, [uno, varios]) {
    return reglasPlural.select(n) === "one" ? uno : varios;
  }
  function distanciaTexto(m) {
    if (m == null) return "";
    return m < 1000 ? `${Math.max(10, Math.round(m / 10) * 10)} m` : `${decimales.format(m / 1000)} km`;
  }
  function haceTexto(momento, ahora) {
    if (!momento) return "";
    const s = Math.max(0, (ahora - (typeof momento === "number" ? momento : Date.parse(momento))) / 1000);
    if (s < 10) return relativo.format(0, "second");
    if (s < 60) return relativo.format(-Math.floor(s / 10) * 10, "second");
    if (s < 3600) return relativo.format(-Math.floor(s / 60), "minute");
    if (s < 86400) return relativo.format(-Math.floor(s / 3600), "hour");
    return relativo.format(-Math.floor(s / 86400), "day");
  }
  function escapar(texto) {
    return String(texto).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  }
  // «Carrer de » se pinta más tenue: lo que distingue una calle es el resto del nombre
  const PREFIJO = /^(carrer|avinguda|plaça|passeig|gran via|calle|avenida|plaza)\s+(de\s+la\s+|de\s+les\s+|dels?\s+|de\s+l'|d'|de\s+)?/i;
  function partirCalle(calle) {
    const m = calle.match(PREFIJO);
    return m ? [m[0], calle.slice(m[0].length)] : ["", calle];
  }
  function slug(texto) {
    return texto.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-");
  }
  // Lo que se pinta: libre / ocupada / sin (sin dato, o plaza fuera de servicio)
  function estadoVisual(p) {
    if (!p || p.estado !== "activo" || p.ocupada == null) return "sin";
    return p.ocupada ? "ocupada" : "libre";
  }
  function guardado(clave) {
    try { return localStorage.getItem(clave); } catch { return null; }
  }
  function guardar(clave, valor) {
    try { localStorage.setItem(clave, valor); } catch { /* navegación privada: no se recuerda */ }
  }

  // ---------- Plano de calles ----------
  // Las calles se dibujan con su anchura real y se funden con el fondo lejos del barrio
  const ANCHO_CALLE_M = { secondary: 22, tertiary: 15, residential: 11 };
  const COLOR_CALLE = { secondary: [37, 54, 81], tertiary: [32, 48, 73], residential: [27, 41, 63] };
  const COLOR_FONDO = [10, 20, 34];   // --fondo-hondo: las manzanas
  const NITIDO_M = 560;               // hasta aquí, el plano entero
  const FUNDIDO_M = 950;              // desde aquí, casi fundido con el fondo

  function metrosPorPixel(zoom) {
    return (156543.03392 * Math.cos((config.barrio.centro.lat * Math.PI) / 180)) / 2 ** zoom;
  }
  // Color opaco (mezclado con el fondo) en vez de transparencia: así no se marcan los cruces
  function colorCalle(tipo, distancia) {
    const f = distancia <= NITIDO_M ? 0 : Math.min(1, (distancia - NITIDO_M) / (FUNDIDO_M - NITIDO_M)) * 0.85;
    const base = COLOR_CALLE[tipo] || COLOR_CALLE.residential;
    return "#" + base.map((c, i) => Math.round(c + (COLOR_FONDO[i] - c) * f).toString(16).padStart(2, "0")).join("");
  }
  // Punto a mitad de recorrido de una calle (GeoJSON: [lng, lat]) y ángulo del tramo, para su nombre
  function puntoMedio(coordenadas) {
    const puntos = coordenadas.map(([lng, lat]) => ({ lat, lng }));
    const tramos = puntos.slice(1).map((b, i) => metros(puntos[i], b));
    const longitud = tramos.reduce((a, b) => a + b, 0);
    let recorrido = 0;
    for (let i = 0; i < tramos.length; i++) {
      if (recorrido + tramos[i] >= longitud / 2) {
        const a = puntos[i];
        const b = puntos[i + 1];
        const f = tramos[i] ? (longitud / 2 - recorrido) / tramos[i] : 0;
        const lat = a.lat + (b.lat - a.lat) * f;
        let angulo = (Math.atan2(-(b.lat - a.lat), (b.lng - a.lng) * Math.cos((lat * Math.PI) / 180)) * 180) / Math.PI;
        if (angulo > 90) angulo -= 180;   // el texto nunca boca abajo
        if (angulo < -90) angulo += 180;
        return { lat, lng: a.lng + (b.lng - a.lng) * f, angulo, longitud };
      }
      recorrido += tramos[i];
    }
    return null;
  }

  // ---------- Dígitos que ruedan ----------
  // Cada cifra es una tira 0-9 que se desplaza; las celdas se emparejan desde la derecha
  function celdaDigito(digito) {
    const celda = document.createElement("span");
    celda.className = "digitos__celda";
    celda.setAttribute("aria-hidden", "true");
    const tira = document.createElement("span");
    tira.className = "digitos__tira";
    tira.style.setProperty("--d", digito);   // nace ya en su sitio: sin animación de entrada
    for (let i = 0; i < 10; i++) tira.appendChild(document.createElement("span")).textContent = i;
    celda.appendChild(tira);
    return celda;
  }

  function pintarDigitos(el, valor) {
    const texto = valor == null || Number.isNaN(valor) ? "–" : String(valor);
    if (!el._lector) {
      el.textContent = "";
      el.classList.add("digitos");
      el._lector = el.appendChild(document.createElement("span"));
      el._lector.className = "solo-lectores";
    }
    el._lector.textContent = texto;
    let suelto = el.querySelector(":scope > .digitos__texto");
    const celdas = [...el.querySelectorAll(":scope > .digitos__celda")];
    if (!/^\d+$/.test(texto)) {
      celdas.forEach((c) => c.remove());
      if (!suelto) {
        suelto = el.appendChild(document.createElement("span"));
        suelto.className = "digitos__texto";
        suelto.setAttribute("aria-hidden", "true");
      }
      suelto.textContent = texto;
      return;
    }
    suelto?.remove();
    while (celdas.length > texto.length) celdas.shift().remove();
    while (celdas.length < texto.length) {
      const nueva = celdaDigito(texto[texto.length - celdas.length - 1]);
      el.insertBefore(nueva, celdas[0] || null);
      celdas.unshift(nueva);
    }
    celdas.forEach((celda, i) => celda.firstChild.style.setProperty("--d", texto[i]));
  }

  // ---------- Sonido (opcional, apagado por defecto) ----------
  let audio = null;
  function prepararAudio() {
    try {
      audio = audio || new (window.AudioContext || window.webkitAudioContext)();
      if (audio.state === "suspended") audio.resume();
    } catch { audio = null; }
  }
  function sonar() {
    prepararAudio();
    if (!audio) return;
    // Dos notas suaves que suben (la → mi): «hay hueco»
    const t0 = audio.currentTime + 0.02;
    [[880, 0], [1318.5, 0.12]].forEach(([frecuencia, retraso]) => {
      const osc = audio.createOscillator();
      const volumen = audio.createGain();
      osc.type = "sine";
      osc.frequency.value = frecuencia;
      volumen.gain.setValueAtTime(0.0001, t0 + retraso);
      volumen.gain.exponentialRampToValueAtTime(0.16, t0 + retraso + 0.02);
      volumen.gain.exponentialRampToValueAtTime(0.0001, t0 + retraso + 0.35);
      osc.connect(volumen).connect(audio.destination);
      osc.start(t0 + retraso);
      osc.stop(t0 + retraso + 0.4);
    });
  }

  const ICONO_ENCUADRE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9V5.5A1.5 1.5 0 0 1 5.5 4H9M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9M20 15v3.5a1.5 1.5 0 0 1-1.5 1.5H15M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15"/></svg>';

  document.addEventListener("alpine:init", () => {
    Alpine.directive("digitos", (el, { expression }, { evaluateLater, effect }) => {
      const leer = evaluateLater(expression);
      effect(() => leer((valor) => pintarDigitos(el, valor)));
    });

    Alpine.data("mapa", () => {
      // Leaflet y los temporizadores viven fuera del estado reactivo (Alpine no debe envolverlos)
      let mapa = null;
      let marcaOrigen = null;
      let linea = null;
      let finArrastre = 0;
      let ultimoAviso = 0;
      let numAvisos = 0;
      let numMarcadores = 0;
      const marcadores = new Map();          // id de plaza → L.Marker
      const etiquetasCalle = [];             // nombres de calle sobre el plano
      const cierres = new Map();             // n.º de aviso → temporizador
      const movil = matchMedia("(max-width: 899px)");
      const reducido = matchMedia("(prefers-reduced-motion: reduce)");

      return {
        t,
        conectado: false,
        cargado: false,
        plazas: {},
        placa: config.placa,
        origen: { ...MERCAT },
        notaOrigen: "",
        orden: [],              // calles por cercanía al origen: solo cambia si cambia el origen
        destino: null,          // { id } · { ninguna: true } si no queda ninguna libre
        excluidas: [],          // plazas ya ofrecidas con «Otra plaza»
        buscando: false,
        enfocada: null,         // calle elegida en el tablero
        previa: null,           // calle bajo el ratón o con el foco
        recien: {},             // plazas que se acaban de liberar (dura lo que su animación)
        avisos: [],
        hoja: "asomada",        // hoja del móvil: mini · asomada · abierta
        sonido: guardado("hueco_sonido") === "1",
        ahora: Date.now(),
        actualizado: null,

        init() {
          // Las x-ref de los hijos existen en el siguiente tick, no durante init()
          this.$nextTick(() => {
            this.crearMapa();
            // Tras arrastrar la hoja no se dispara el clic del botón que había debajo
            this.$refs.panel.addEventListener("click", (e) => {
              if (performance.now() - finArrastre < 80) { e.stopPropagation(); e.preventDefault(); }
            }, true);
            this.colocarHoja();
          });
          Hueco.conectar("/ws", {
            alMensaje: (tipo, datos) => this.alMensaje(tipo, datos),
            alEstado: (abierto) => { this.conectado = abierto; },
          });
          setInterval(() => { this.ahora = Date.now(); }, 5000);
          movil.addEventListener("change", () => this.colocarHoja());
          window.addEventListener("resize", () => this.colocarHoja());
          // Con el sonido activado de otra visita, el navegador pide un gesto antes de sonar
          if (this.sonido) document.addEventListener("pointerdown", prepararAudio, { once: true });
        },

        // x-show muestra los elementos en el siguiente fotograma: para medir hay que esperar a ese
        despues(funcion) {
          this.$nextTick(() => requestAnimationFrame(() => requestAnimationFrame(funcion)));
        },

        // ---------- Datos derivados ----------
        get activas() { return Object.values(this.plazas).filter((p) => p.estado === "activo"); },
        get libres() { return this.activas.filter((p) => p.ocupada === false).length; },
        get total() { return this.cargado ? this.activas.length : config.inicial.total; },
        get cifra() { return this.cargado ? this.libres : config.inicial.libres; },
        get textoLibres() { return plural(this.cifra, t.libres_n); },
        get textoTotal() { return rellenar(t.de_total, { total: this.total }); },
        get textoActualizado() {
          return this.actualizado ? rellenar(t.actualizado, { hace: haceTexto(this.actualizado, this.ahora) }) : "";
        },
        get fisica() { return this.plazas[config.sensor_fisico] || null; },
        get estadoPlaca() {
          const placa = this.placa;
          if (!placa) return "buscando";
          if (placa.en_directo) return "directo";
          if (placa.virtual) return "virtual";
          if (placa.conexion === "real" && placa.sin_senal) return "sin_senal";
          return "buscando";
        },
        get textoPlaca() {
          return { directo: t.estado_directo, virtual: t.estado_virtual, sin_senal: t.estado_sin_senal,
            buscando: t.estado_buscando }[this.estadoPlaca];
        },
        // Lo simulado se dice: la plaza física solo cuenta como real con la placa en directo
        get textoHonesto() {
          return rellenar(this.estadoPlaca === "directo" ? t.honesto_directo : t.honesto_virtual,
            { sensor: config.sensor_fisico });
        },
        get destinoPlaza() { return this.destino?.id ? this.plazas[this.destino.id] || null : null; },
        get destinoTachado() { return !!this.destinoPlaza && estadoVisual(this.destinoPlaza) !== "libre"; },
        get rutaUrl() {
          const p = this.destinoPlaza;
          return p ? `https://www.google.com/maps/dir/?api=1&destination=${p.lat},${p.lng}&travelmode=driving` : "#";
        },
        get lineaDistancia() {
          const p = this.destinoPlaza;
          if (!p) return "";
          const origen = this.origen.tipo === "ti" ? t.origen_ti : t.origen_mercat;
          const cifra = `<span class="cifras">${escapar(distanciaTexto(metros(this.origen, p)))}</span>`;
          return escapar(rellenar(t.en_linea_recta, { distancia: "\u0000", origen })).replace("\u0000", cifra);
        },
        get textoOcupada() {
          return this.destinoPlaza ? rellenar(t.ocupada_hace, { hace: haceTexto(this.destinoPlaza.ultimo_cambio, this.ahora) }) : "";
        },
        // Junto a la plaza elegida: si es simulada se dice (la física solo cuenta como real en directo)
        get etiquetaDestino() {
          const p = this.destinoPlaza;
          if (!p) return "";
          return p.tipo === "fisico" && this.estadoPlaca === "directo" ? `${t.sensor_fisico} · ${t.estado_directo}` : t.simulada;
        },
        get textoOrden() { return this.origen.tipo === "ti" ? t.calles_orden_ti : t.calles_orden_mercat; },

        // El tablero: una fila por calle, en el orden fijado; dentro, las plazas de la más cercana a la más lejana
        get filas() {
          const porCalle = new Map();
          for (const p of Object.values(this.plazas)) {
            if (!porCalle.has(p.calle)) porCalle.set(p.calle, []);
            porCalle.get(p.calle).push(p);
          }
          return this.orden.filter((calle) => porCalle.has(calle)).map((calle) => {
            const plazas = porCalle.get(calle).sort((a, b) => metros(this.origen, a) - metros(this.origen, b));
            const libres = plazas.filter((p) => estadoVisual(p) === "libre");
            const [prefijo, nombre] = partirCalle(calle);
            return {
              calle, prefijo, nombre, plazas, vt: `fila-${slug(calle)}`,
              total: plazas.filter((p) => p.estado === "activo").length,
              libres: libres.length,
              distancia: libres.length ? metros(this.origen, libres[0]) : null,
            };
          });
        },

        // ---------- Textos para la plantilla ----------
        fmt: rellenar,
        plural,
        distancia: distanciaTexto,
        hace(momento) { return haceTexto(momento, this.ahora); },
        estadoDe(p) { return estadoVisual(p); },
        textoEstado(p) { return { libre: t.libre, ocupada: t.ocupada, sin: t.sin_dato }[estadoVisual(p)]; },
        claseBahia(p) {
          let clases = "bahia--" + estadoVisual(p);
          if (p.tipo === "fisico") clases += " bahia--fisica";
          if (this.recien[p.id]) clases += " bahia--recien";
          return clases;
        },
        etiquetaFila(f) {
          return f.libres
            ? rellenar(t.fila_label, { calle: f.calle, libres: f.libres, total: f.total, distancia: distanciaTexto(f.distancia) })
            : rellenar(t.fila_label_completa, { calle: f.calle, total: f.total });
        },
        get medidaTexto() {
          const d = this.fisica?.distancia_cm;
          if (d == null) return "—";
          return d === 0 ? t.sin_eco : `${d} cm`;
        },
        get anchoMedida() {
          const d = this.fisica?.distancia_cm;
          return d ? (Math.min(d, config.escala_cm) / config.escala_cm) * 100 : 0;
        },
        get etiquetaMedidor() {
          return rellenar(t.medidor_label, { medida: this.medidaTexto, umbral: config.umbral_cm });
        },

        // ---------- Mapa ----------
        crearMapa() {
          const { centro, zoom } = config.barrio;
          mapa = L.map(this.$refs.lienzo, {
            center: [centro.lat, centro.lng], zoom, minZoom: 15, maxZoom: 19,
            zoomControl: false, attributionControl: false, zoomSnap: 0.25, wheelPxPerZoomLevel: 100,
          });
          mapa.createPane("etiquetas");   // nombres de calle: encima de las calles, debajo de los puntos
          Object.assign(mapa.getPane("etiquetas").style, { zIndex: 450, pointerEvents: "none" });

          L.control.attribution({ position: movil.matches ? "topright" : "bottomright", prefix: false }).addTo(mapa);
          L.control.zoom({ position: "bottomright", zoomInTitle: t.acercar, zoomOutTitle: t.alejar }).addTo(mapa);
          const VerTodo = L.Control.extend({ onAdd: () => this.botonVerTodo() });
          new VerTodo({ position: "topright" }).addTo(mapa);

          mapa.on("click", () => {
            if (this.enfocada || this.previa) { this.enfocada = this.previa = null; this.pintarTodos(); }
          });
          mapa.on("moveend", () => this.pintarMarcador(this.fisica));
          this.cargarPlano();
          this.ponerOrigen();
          if (this.cargado) {   // la foto del servidor llegó antes que el mapa
            this.sincronizarMarcadores();
            this.encuadrar(Object.values(this.plazas), 17, false);
          }
        },

        botonVerTodo() {
          const boton = L.DomUtil.create("button", "boton-icono mapa__ver-todo");
          boton.type = "button";
          boton.title = t.ver_todo;
          boton.setAttribute("aria-label", t.ver_todo);
          boton.innerHTML = ICONO_ENCUADRE;
          L.DomEvent.disableClickPropagation(boton);
          L.DomEvent.on(boton, "click", () => this.verTodo());
          return boton;
        },

        // El plano lo dibujamos nosotros con las calles de OpenStreetMap: sin teselas de terceros
        // (ni claves, ni Internet el día de la presentación) y con los colores de la marca.
        async cargarPlano() {
          let calles;
          try {
            calles = await (await fetch("/api/calles")).json();
          } catch {
            return;   // sin plano, los puntos siguen viéndose sobre el fondo
          }
          const centro = config.barrio.punto_partida;
          const orden = { residential: 0, tertiary: 1, secondary: 2 };
          calles.features.sort((a, b) => (orden[a.properties.tipo] ?? 0) - (orden[b.properties.tipo] ?? 0));
          for (const f of calles.features) {
            const medio = puntoMedio(f.geometry.coordinates);
            f.properties.medio = medio;
            f.properties.color = colorCalle(f.properties.tipo, medio ? metros(centro, medio) : FUNDIDO_M);
          }
          const estilo = (f) => ({
            color: f.properties.color, opacity: 1, lineCap: "round", lineJoin: "round",
            weight: Math.max(1.5, (ANCHO_CALLE_M[f.properties.tipo] || ANCHO_CALLE_M.residential) / metrosPorPixel(mapa.getZoom())),
          });
          const capa = L.geoJSON(calles, {
            interactive: false, style: estilo,
            attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
          }).addTo(mapa);
          mapa.setMaxBounds(capa.getBounds().pad(0.5));   // holgado: la hoja del móvil tapa parte del mapa
          this.crearEtiquetas(calles.features);
          mapa.on("zoomend", () => {
            capa.setStyle(estilo);   // las calles conservan su anchura real a cualquier zoom
            this.colocarEtiquetas();
          });
        },

        crearEtiquetas(calles) {
          const centro = config.barrio.punto_partida;
          for (const f of calles) {
            const medio = f.properties.medio;
            if (!medio || medio.longitud < 60 || metros(centro, medio) > NITIDO_M + 150) continue;
            const [prefijo, nombre] = partirCalle(f.properties.nombre);
            const texto = /^carrer/i.test(prefijo) ? nombre : f.properties.nombre;
            const marca = L.marker([medio.lat, medio.lng], {
              pane: "etiquetas", interactive: false, keyboard: false,
              icon: L.divIcon({
                className: `calle-etiqueta calle-etiqueta--${f.properties.tipo}`, iconSize: null,
                // nacen ocultas: colocarEtiquetas solo enciende las que caben (sin destello de nombres al cargar)
                html: `<span class="oculta" style="transform: translate(-50%, -50%) rotate(${medio.angulo.toFixed(1)}deg)">${escapar(texto)}</span>`,
              }),
            }).addTo(mapa);
            marca.getElement()?.setAttribute("aria-hidden", "true");
            etiquetasCalle.push({ marca, calle: f.properties.nombre, tipo: f.properties.tipo, longitud: medio.longitud });
          }
          this.colocarEtiquetas();
        },

        // Un nombre por tramo, solo si cabe en su calle y no pisa otro (primero las calles grandes
        // y las que tienen plazas)
        colocarEtiquetas() {
          const zoom = mapa.getZoom();
          const mpp = metrosPorPixel(zoom);
          const conPlazas = new Set(Object.values(this.plazas).map((p) => p.calle));
          const peso = (e) => ({ secondary: 3, tertiary: 2 }[e.tipo] || 1) + (conPlazas.has(e.calle) ? 1.5 : 0) + e.longitud / 1000;
          const puestas = [];
          const centros = new Map();   // calle → centros ya rotulados (el mismo nombre, bien separado)
          for (const e of [...etiquetasCalle].sort((a, b) => peso(b) - peso(a))) {
            const el = e.marca.getElement()?.firstElementChild;
            if (!el) continue;
            let ver = zoom >= ({ secondary: 15.25, tertiary: 15.75 }[e.tipo] || 16) && e.longitud / mpp >= el.offsetWidth + 16;
            if (ver) {
              const c = el.getBoundingClientRect();
              const x = (c.left + c.right) / 2;
              const y = (c.top + c.bottom) / 2;
              const repetida = (centros.get(e.calle) || []).some(([cx, cy]) => Math.hypot(cx - x, cy - y) < 360);
              ver = !repetida && !puestas.some((o) => c.left < o.right + 8 && c.right > o.left - 8 && c.top < o.bottom + 8 && c.bottom > o.top - 8);
              if (ver) {
                puestas.push(c);
                centros.set(e.calle, [...(centros.get(e.calle) || []), [x, y]]);
              }
            }
            el.classList.toggle("oculta", !ver);
          }
        },

        relleno() {
          const abajo = movil.matches ? this.altoVisible(this.hoja) : 0;
          return { paddingTopLeft: [40, 64], paddingBottomRight: [56, abajo + 40] };
        },

        encuadrar(puntos, maxZoom, animar = true) {
          if (!mapa || !puntos.length) return;
          const limites = L.latLngBounds(puntos.map((p) => [p.lat, p.lng]));
          const opciones = { ...this.relleno(), maxZoom };
          if (animar && !reducido.matches) mapa.flyToBounds(limites, { ...opciones, duration: 0.7 });
          else mapa.fitBounds(limites, { ...opciones, animate: false });
        },

        ponerOrigen() {
          if (!mapa) return;
          marcaOrigen?.remove();
          const etiqueta = this.origen.tipo === "ti" ? t.tu : t.mercat;
          marcaOrigen = L.marker([this.origen.lat, this.origen.lng], {
            icon: L.divIcon({ className: "pm-envoltorio", html: `<div class="origen"><i></i><b>${escapar(etiqueta)}</b></div>`, iconSize: [28, 28] }),
            interactive: false, keyboard: false, zIndexOffset: 800,
          }).addTo(mapa);
          marcaOrigen.getElement()?.setAttribute("aria-hidden", "true");
        },

        crearMarcador(p) {
          const fisica = p.tipo === "fisico";
          const retraso = ((numMarcadores++ * 0.618) % 1) * 3;   // halos desacompasados, no en bloque
          const chip = fisica ? '<span class="pm__chip"><i></i><span></span></span>' : "";
          const marca = L.marker([p.lat, p.lng], {
            icon: L.divIcon({
              className: "pm-envoltorio", iconSize: [28, 28],
              html: `<div class="pm" style="--retraso:${retraso.toFixed(2)}s"><span class="pm__halo"></span><span class="pm__forma"></span>${chip}</div>`,
            }),
            keyboard: false, riseOnHover: true,
          });
          marca.bindTooltip(() => this.textoTooltip(this.plazas[p.id]), { direction: "top", offset: [0, -10], opacity: 1 });
          marca.on("click", () => {
            const actual = this.plazas[p.id];
            if (estadoVisual(actual) === "libre") this.elegir(actual.id);
          });
          marca.addTo(mapa);
          // El tablero es el camino accesible: los puntos del mapa se ocultan a los lectores de pantalla
          marca.getElement()?.setAttribute("aria-hidden", "true");
          marcadores.set(p.id, marca);
        },

        sincronizarMarcadores() {
          if (!mapa) return;
          for (const [id, marca] of marcadores) {
            if (!this.plazas[id]) { marca.remove(); marcadores.delete(id); }
          }
          for (const p of Object.values(this.plazas)) {
            if (!marcadores.has(p.id)) this.crearMarcador(p);
            else marcadores.get(p.id).setLatLng([p.lat, p.lng]);
            this.pintarMarcador(p);
          }
        },

        pintarMarcador(p) {
          const marca = p && marcadores.get(p.id);
          const el = marca?.getElement()?.firstElementChild;
          if (!el) return;
          const resaltada = this.previa ?? this.enfocada;
          const esDestino = this.destino?.id === p.id;
          const clases = ["pm", "pm--" + estadoVisual(p)];
          if (p.tipo === "fisico") clases.push("pm--fisica");
          if (resaltada && p.calle === resaltada) clases.push("pm--enfocada");
          if (esDestino) clases.push("pm--destino", ...(this.destinoTachado ? ["pm--tachada"] : []));
          if (this.recien[p.id]) clases.push("pm--recien");
          el.className = clases.join(" ");
          el.dataset.etiqueta = esDestino ? t.destino : "";
          marca.setZIndexOffset(esDestino ? 1000 : p.tipo === "fisico" ? 500 : 0);
          if (p.tipo === "fisico") {
            const chip = el.querySelector(".pm__chip");
            const estado = this.estadoPlaca;
            chip.lastElementChild.textContent = `${p.id} · ${this.textoPlaca.split(" · ")[0]}`;
            // A la izquierda si cabe; si no, debajo; y si tampoco, a la derecha (lejos del punto del Mercat)
            const x = mapa.latLngToContainerPoint([p.lat, p.lng]).x;
            const ancho = chip.offsetWidth;
            const sitio = x < 0 || x >= ancho + 34 ? "" : x >= ancho / 2 + 8 ? " pm__chip--abajo" : " pm__chip--derecha";
            chip.className = "pm__chip" + sitio + (estado === "directo" ? " pm__chip--directo" : estado === "virtual" ? " pm__chip--virtual" : "");
          }
        },

        pintarTodos() {
          for (const p of Object.values(this.plazas)) this.pintarMarcador(p);
        },

        textoTooltip(p) {
          if (!p) return "";
          let html = `<b>${escapar(this.textoEstado(p))}</b> · ${escapar(p.calle)}`;
          if (p.tipo === "fisico") html += `<br><small>${escapar(t.sensor_fisico)} ${escapar(p.id)} · ${escapar(this.textoPlaca)}</small>`;
          if (p.ultimo_cambio) html += `<br><small>${escapar(rellenar(t.tooltip_hace, { hace: this.hace(p.ultimo_cambio) }))}</small>`;
          return html;
        },

        dibujarLinea() {
          linea?.remove();
          linea = null;
          const p = this.destinoPlaza;
          if (!p || !mapa) return;
          // Línea recta y discontinua: no es una ruta, solo la dirección
          linea = L.polyline([[this.origen.lat, this.origen.lng], [p.lat, p.lng]], {
            color: "#F6F7F4", weight: 2, opacity: 0.75, dashArray: "1 7", lineCap: "round", interactive: false,
          }).addTo(mapa);
        },

        // ---------- Mensajes del servidor ----------
        alMensaje(tipo, datos) {
          this.actualizado = Date.now();
          if (tipo === "snapshot") {
            this.plazas = Object.fromEntries(datos.plazas.map((p) => [p.id, p]));
            this.placa = datos.placa;
            this.sincronizarMarcadores();
            this.ordenar(false);
            if (!this.cargado) {
              this.cargado = true;
              this.despues(() => {
                this.colocarHoja();   // con el tablero ya pintado, la hoja asoma justo hasta él
                this.encuadrar(Object.values(this.plazas), 17, false);
              });
            }
            if (this.destino?.id) this.dibujarLinea();
          } else if (tipo === "plaza") {
            this.actualizarPlaza(datos);
          } else if (tipo === "placa") {
            this.placa = datos;
            this.pintarMarcador(this.fisica);
          }
        },

        actualizarPlaza(p) {
          const antes = this.plazas[p.id];
          if (p.estado === "baja") {
            delete this.plazas[p.id];
            marcadores.get(p.id)?.remove();
            marcadores.delete(p.id);
            this.ordenar(false);
            return;
          }
          this.plazas[p.id] = p;
          if (!marcadores.has(p.id)) { if (mapa) this.crearMarcador(p); }
          else if (!antes || antes.lat !== p.lat || antes.lng !== p.lng) marcadores.get(p.id).setLatLng([p.lat, p.lng]);
          if (!antes || antes.calle !== p.calle) this.ordenar(false);
          if (antes?.ocupada === true && p.ocupada === false && p.estado === "activo") this.alLiberarse(p);
          this.pintarMarcador(p);
        },

        alLiberarse(p) {
          this.recien[p.id] = true;
          setTimeout(() => {
            delete this.recien[p.id];
            this.pintarMarcador(this.plazas[p.id]);
          }, 4500);
          const esperando = !!this.destino?.ninguna;
          if (esperando) this.elegirMasCercana();
          const d = metros(this.origen, p);
          const ahora = Date.now();
          if (!esperando && (d > AVISO_RADIO_M || ahora - ultimoAviso < AVISO_PAUSA_MS)) return;
          ultimoAviso = ahora;
          const aviso = {
            n: ++numAvisos, id: p.id,
            texto: t.liberada,
            sub: rellenar(t.liberada_dist, { calle: p.calle, distancia: distanciaTexto(d) }),
          };
          this.avisos = [...this.avisos.slice(-1), aviso];   // como mucho dos a la vez
          this.programarCierre(aviso.n, AVISO_DURA_MS);
          if (this.sonido) sonar();
        },

        // Los avisos se van solos, pero no mientras el ratón o el foco están encima
        programarCierre(n, ms) {
          clearTimeout(cierres.get(n));
          cierres.set(n, setTimeout(() => this.quitarAviso(n), ms));
        },
        pausarAviso(n) { clearTimeout(cierres.get(n)); },
        quitarAviso(n) {
          clearTimeout(cierres.get(n));
          cierres.delete(n);
          this.avisos = this.avisos.filter((a) => a.n !== n);
        },
        irA(n, id) {
          this.quitarAviso(n);
          if (estadoVisual(this.plazas[id]) === "libre") this.elegir(id);
        },

        // ---------- Tablero ----------
        ordenar(animar) {
          const cerca = new Map();
          for (const p of Object.values(this.plazas)) {
            const d = metros(this.origen, p);
            if (!cerca.has(p.calle) || d < cerca.get(p.calle)) cerca.set(p.calle, d);
          }
          const nuevo = [...cerca.keys()].sort((a, b) => cerca.get(a) - cerca.get(b));
          if (nuevo.join("|") === this.orden.join("|")) return;
          if (animar && document.startViewTransition && !reducido.matches) {
            document.startViewTransition(() => { this.orden = nuevo; return this.$nextTick(); });
          } else {
            this.orden = nuevo;
          }
        },

        previsualizar(calle) {
          if (this.previa === calle) return;
          this.previa = calle;
          this.pintarTodos();
        },

        enfocarCalle(calle) {
          this.enfocada = this.enfocada === calle ? null : calle;
          this.pintarTodos();
          if (!this.enfocada) return;
          if (movil.matches) this.ponerHoja("mini");
          this.despues(() => this.encuadrar(Object.values(this.plazas).filter((p) => p.calle === calle), 18));
        },

        verTodo() {
          this.enfocada = this.previa = null;
          this.pintarTodos();
          this.encuadrar(Object.values(this.plazas), 17);
        },

        verFisica() {
          const p = this.fisica;
          if (!p) return;
          if (movil.matches) this.ponerHoja("mini");
          this.despues(() => {
            this.encuadrar([p], 18);
            setTimeout(() => marcadores.get(p.id)?.openTooltip(), reducido.matches ? 0 : 800);
          });
        },

        alEscape() {
          if (this.avisos.length) { this.avisos.forEach((a) => this.quitarAviso(a.n)); return; }
          if (this.enfocada || this.previa) { this.enfocada = this.previa = null; this.pintarTodos(); }
        },

        // ---------- «Llévame a la más cercana» ----------
        async llevame() {
          if (this.buscando || !this.cargado) return;
          this.buscando = true;
          const { origen, nota } = await this.buscarOrigen();
          this.buscando = false;
          this.notaOrigen = nota;
          this.origen = origen;
          this.ponerOrigen();
          this.ordenar(true);
          this.excluidas = [];
          this.elegirMasCercana();
          this.despues(() => this.$refs.destinoTitulo?.focus({ preventScroll: true }));
        },

        // La ubicación solo se pide al pulsar, y no sale del navegador: el cálculo se hace aquí
        buscarOrigen() {
          if (!window.isSecureContext || !navigator.geolocation) return Promise.resolve({ origen: { ...MERCAT }, nota: t.geo_no });
          return new Promise((resolver) => {
            let hecho = false;
            const terminar = (resultado) => { if (!hecho) { hecho = true; resolver(resultado); } };
            const reserva = setTimeout(() => terminar({ origen: { ...MERCAT }, nota: t.geo_error }), 12000);
            navigator.geolocation.getCurrentPosition(
              (pos) => {
                clearTimeout(reserva);
                const aqui = { lat: pos.coords.latitude, lng: pos.coords.longitude, tipo: "ti" };
                terminar(metros(aqui, config.barrio.centro) > LEJOS_M
                  ? { origen: { ...MERCAT }, nota: t.geo_lejos }
                  : { origen: aqui, nota: "" });
              },
              (error) => {
                clearTimeout(reserva);
                terminar({ origen: { ...MERCAT }, nota: error.code === 1 ? t.geo_no : t.geo_error });
              },
              { enableHighAccuracy: true, timeout: 8000, maximumAge: 30000 },
            );
          });
        },

        elegirMasCercana() {
          const candidatas = (fuera) => this.activas.filter((p) => p.ocupada === false && !fuera.includes(p.id));
          let libres = candidatas(this.excluidas);
          if (!libres.length && this.excluidas.length) {
            // Ya se han ofrecido todas: se vuelve a empezar (menos la que se está viendo)
            this.excluidas = this.destino?.id ? [this.destino.id] : [];
            libres = candidatas(this.excluidas);
          }
          if (!libres.length) {
            const anterior = this.destino?.id;
            this.destino = { ninguna: true };
            this.dibujarLinea();
            if (anterior) this.pintarMarcador(this.plazas[anterior]);
            return;
          }
          libres.sort((a, b) => metros(this.origen, a) - metros(this.origen, b));
          this.elegir(libres[0].id);
        },

        elegir(id) {
          const anterior = this.destino?.id;
          this.destino = { id };
          marcadores.get(id)?.closeTooltip();
          if (anterior && anterior !== id) this.pintarMarcador(this.plazas[anterior]);
          this.pintarMarcador(this.plazas[id]);
          this.dibujarLinea();
          if (movil.matches) this.ponerHoja("mini");
          this.despues(() => this.encuadrar([this.origen, this.plazas[id]], 18));
        },

        otraPlaza() {
          if (this.destino?.id) this.excluidas.push(this.destino.id);
          this.elegirMasCercana();
        },

        cerrarDestino() {
          const id = this.destino?.id;
          this.destino = null;
          this.excluidas = [];
          this.dibujarLinea();
          if (id) this.pintarMarcador(this.plazas[id]);
          if (movil.matches && this.hoja === "mini") this.ponerHoja("asomada");
          this.despues(() => this.$refs.llevame?.focus({ preventScroll: true }));
        },

        alCambiarSonido() {
          guardar("hueco_sonido", this.sonido ? "1" : "0");
          if (this.sonido) sonar();   // es un gesto del usuario: suena y sirve de prueba
        },

        // ---------- Hoja inferior (solo móvil) ----------
        // Cuánto se ve de la hoja en cada estado. mini: hasta el botón (o la plaza elegida);
        // asomada: además, el título del tablero y el comienzo de la primera calle
        altoVisible(estado) {
          const panel = this.$refs.panel;
          if (estado === "abierta") return panel.offsetHeight;
          const arriba = panel.getBoundingClientRect().top - this.$refs.cuerpo.scrollTop;
          const clave = this.destino ? this.$refs.destino : this.$refs.accion;
          let alto = clave.getBoundingClientRect().bottom - arriba + 16;
          if (estado === "asomada") alto = this.$refs.tablero.getBoundingClientRect().top - arriba + 76;
          return Math.min(panel.offsetHeight, window.innerHeight * 0.6, Math.max(alto, 160));
        },

        ponerHoja(estado) {
          this.hoja = estado;
          this.despues(() => this.colocarHoja());
        },

        colocarHoja() {
          const panel = this.$refs.panel;
          if (!movil.matches) { panel.style.removeProperty("--hoja-y"); return; }
          if (this.hoja !== "abierta") this.$refs.cuerpo.scrollTop = 0;
          panel.style.setProperty("--hoja-y", `${Math.max(0, panel.offsetHeight - this.altoVisible(this.hoja))}px`);
        },

        alternarHoja() {
          this.ponerHoja(this.hoja === "abierta" ? "asomada" : "abierta");
        },

        // Si se desplaza el contenido con la hoja a medias, se abre entera
        alDesplazar() {
          if (movil.matches && this.hoja !== "abierta" && this.$refs.cuerpo.scrollTop > 6) this.ponerHoja("abierta");
        },

        arrastrar(e) {
          if (!movil.matches || (e.pointerType === "mouse" && e.button !== 0)) return;
          const panel = this.$refs.panel;
          const y0 = new DOMMatrixReadOnly(getComputedStyle(panel).transform).m42;
          const inicio = e.clientY;
          const t0 = performance.now();
          let movido = false;
          const mover = (ev) => {
            const dy = ev.clientY - inicio;
            if (!movido) {
              if (Math.abs(dy) < 6) return;
              movido = true;
              panel.classList.add("panel--arrastrando");
            }
            const maximo = panel.offsetHeight - this.altoVisible("mini");
            panel.style.setProperty("--hoja-y", `${Math.min(Math.max(y0 + dy, 0), maximo)}px`);
          };
          const soltar = (ev) => {
            window.removeEventListener("pointermove", mover);
            window.removeEventListener("pointerup", soltar);
            window.removeEventListener("pointercancel", soltar);
            panel.classList.remove("panel--arrastrando");
            if (!movido) return;
            finArrastre = performance.now();
            const dy = ev.clientY - inicio;
            const velocidad = dy / Math.max(1, finArrastre - t0);   // px/ms; positivo = hacia abajo
            const destinoY = y0 + dy + velocidad * 200;
            const alto = panel.offsetHeight;
            const [estado] = ["abierta", "asomada", "mini"]
              .map((nombre) => [nombre, Math.abs(alto - this.altoVisible(nombre) - destinoY)])
              .sort((a, b) => a[1] - b[1])[0];
            this.ponerHoja(estado);
          };
          window.addEventListener("pointermove", mover);
          window.addEventListener("pointerup", soltar);
          window.addEventListener("pointercancel", soltar);
        },
      };
    });
  });
})();
