/* Panel de administración de HUECO (solo el equipo).
   El plano de Russafa es la mesa de trabajo: cada pestaña le cambia la lente (Arduino vuela a
   HUE-000, Alertas deja encendidos solo los sensores mudos, Plazas pone la mira para colocar uno).
   Los datos llegan por /ws/admin; las acciones van a /admin/api con la sesión del admin.
   Libre u ocupada lo decide cada sensor (en HUE-000, el Arduino): aquí solo se pinta y se cuenta. */
(function () {
  "use strict";

  const config = JSON.parse(document.getElementById("config-admin").textContent);
  const { escapar, estadoVisual } = Hueco.util;
  const FISICO = config.sensor_fisico;
  const UMBRAL_CM = config.umbral_cm;   // solo para dibujar la línea: el umbral lo aplica el sketch
  const ESCALA_CM = config.escala_cm;
  const PESTANAS = ["resumen", "arduino", "plazas", "simulador", "alertas", "leads"];
  const VENTANA_MS = 60000;             // la gráfica enseña el último minuto
  const MAX_LOG = 300;                  // líneas del log serie en pantalla
  const VELOCIDADES = [1, 5, 15, 60, 240];
  const ESTADO_LEAD = { nuevo: "Nuevo", contactado: "Contactado", reunion: "Reunión", cerrado: "Cerrado" };
  const ESTADOS_LEAD_PLURAL = { nuevo: "Nuevos", contactado: "Contactados", reunion: "Reunión", cerrado: "Cerrados" };
  const ZONA = "Europe/Madrid";

  // ---------- Formatos (castellano, hora de Valencia) ----------
  const fmtHora = new Intl.DateTimeFormat("es-ES", { hour: "2-digit", minute: "2-digit", second: "2-digit", timeZone: ZONA });
  const fmtHoraCorta = new Intl.DateTimeFormat("es-ES", { hour: "2-digit", minute: "2-digit", timeZone: ZONA });
  const fmtFecha = new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", timeZone: ZONA });
  const relativo = new Intl.RelativeTimeFormat("es", { numeric: "auto", style: "short" });

  function numero(n, decimales = 0) {
    if (n == null || Number.isNaN(n)) return "–";
    return new Intl.NumberFormat("es-ES", { maximumFractionDigits: decimales }).format(n);
  }
  function porcentaje(v) { return v == null ? "–" : String(Math.round(v * 100)); }
  function tiempo(momento) { return typeof momento === "number" ? momento : Date.parse(momento); }
  function haceTexto(momento, ahora) {
    if (!momento) return "";
    const s = Math.max(0, (ahora - tiempo(momento)) / 1000);
    if (s < 10) return relativo.format(0, "second");
    if (s < 60) return relativo.format(-Math.floor(s / 10) * 10, "second");
    if (s < 3600) return relativo.format(-Math.floor(s / 60), "minute");
    if (s < 86400) return relativo.format(-Math.floor(s / 3600), "hour");
    return relativo.format(-Math.floor(s / 86400), "day");
  }
  function duracionTexto(desde, hasta) {
    const min = Math.max(0, Math.round((tiempo(hasta) - tiempo(desde)) / 60000));
    if (min < 1) return "menos de 1 min";
    if (min < 60) return `${min} min`;
    return `${Math.floor(min / 60)} h ${min % 60} min`;
  }
  const redondear = (v) => Math.round(v * 1e6) / 1e6;
  const normalizar = (texto) => texto.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

  // ---------- Peticiones al servidor ----------
  const CAMPOS = {
    id: "el ID", calle: "la calle", lat: "la latitud", lng: "la longitud", estado: "el estado",
    ayuntamiento: "el ayuntamiento", nombre: "el nombre", email: "el correo", telefono: "el teléfono",
    plazas_estimadas: "las plazas estimadas", notas: "las notas", minutos: "los minutos",
    velocidad: "la velocidad", comando: "el carácter", distancia_cm: "la distancia",
  };
  async function api(metodo, ruta, cuerpo) {
    let respuesta;
    try {
      respuesta = await fetch(ruta, {
        method: metodo, credentials: "same-origin",
        headers: cuerpo === undefined ? {} : { "Content-Type": "application/json" },
        body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
      });
    } catch {
      throw new Error("No hay conexión con la web de HUECO: ¿sigue arrancada?");
    }
    if (respuesta.status === 401) {
      location.assign("/admin/entrar");
      throw new Error("La sesión ha caducado: vuelve a entrar.");
    }
    if (respuesta.status === 204) return null;
    const datos = await respuesta.json().catch(() => null);
    if (respuesta.ok) return datos;
    const detalle = datos?.detail;
    if (Array.isArray(detalle)) {   // validación de FastAPI: se dice qué campo revisar
      const campos = [...new Set(detalle.map((e) => CAMPOS[e.loc?.at(-1)] || "los datos"))];
      throw new Error(`Revisa ${campos.join(", ")}.`);
    }
    throw new Error(detalle || `La web ha contestado con un error (${respuesta.status}).`);
  }

  // ---------- Calle más cercana a un punto (para el sensor nuevo) ----------
  function calleMasCercana(features, punto) {
    if (!features) return "";
    const cos = Math.cos((punto.lat * Math.PI) / 180);
    const xy = ([lng, lat]) => [(lng - punto.lng) * cos * 111320, (lat - punto.lat) * 110540];
    let mejor = "";
    let minimo = Infinity;
    for (const f of features) {
      const c = f.geometry.coordinates.map(xy);
      for (let i = 1; i < c.length; i++) {
        const [ax, ay] = c[i - 1];
        const dx = c[i][0] - ax;
        const dy = c[i][1] - ay;
        const largo = dx * dx + dy * dy;
        const t = largo ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / largo)) : 0;
        const d = Math.hypot(ax + t * dx, ay + t * dy);
        if (d < minimo) { minimo = d; mejor = f.properties.nombre; }
      }
    }
    return minimo < 60 ? mejor : "";   // más lejos de 60 m no se adivina
  }

  // ---------- Log serie: una línea por nota (se pinta a mano: llegan varias por segundo) ----------
  const DIRECCION = { tx: "tx", rx: "rx", descartada: "descartada", sin_respuesta: "espera", info: "info", aviso: "aviso", error: "error" };
  const LECTOR = { tx: "Enviado", rx: "Recibido", descartada: "Descartado", sin_respuesta: "Sin respuesta", info: "Info", aviso: "Aviso", error: "Error" };
  const ES_DATO = new Set(["tx", "rx", "descartada", "sin_respuesta"]);

  function lineaLog(nota) {
    const li = document.createElement("li");
    li.className = `log__linea log__linea--${nota.tipo}${nota.sondeo ? " log__linea--sondeo" : ""}`;
    const hora = document.createElement("time");
    hora.className = "log__hora cifras";
    hora.dateTime = nota.ts || "";
    hora.textContent = nota.ts ? fmtHora.format(tiempo(nota.ts)) : "";
    const dir = document.createElement("i");
    dir.className = `dir dir--${DIRECCION[nota.tipo] || "info"}`;
    dir.setAttribute("aria-hidden", "true");
    const lector = document.createElement("span");
    lector.className = "solo-lectores";
    lector.textContent = `${LECTOR[nota.tipo] || "Nota"}: `;
    const texto = document.createElement(ES_DATO.has(nota.tipo) ? "code" : "span");
    texto.className = ES_DATO.has(nota.tipo) ? "log__texto cifras" : "log__texto";
    texto.textContent = nota.texto;
    li.append(hora, dir, lector, texto);
    const extra = [nota.detalle, nota.ms != null ? `${Math.round(nota.ms)} ms` : ""].filter(Boolean).join(" · ");
    if (extra) {
      const detalle = document.createElement("span");
      detalle.className = "log__detalle";
      detalle.textContent = extra;
      li.append(detalle);
    }
    return li;
  }

  // ---------- SVG ----------
  const NS = "http://www.w3.org/2000/svg";
  function nodo(tipo, atributos, padre) {
    const el = document.createElementNS(NS, tipo);
    for (const [k, v] of Object.entries(atributos)) el.setAttribute(k, v);
    padre?.appendChild(el);
    return el;
  }

  const ICONO_ENCUADRE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9V5.5A1.5 1.5 0 0 1 5.5 4H9M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9M20 15v3.5a1.5 1.5 0 0 1-1.5 1.5H15M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15"/></svg>';

  document.addEventListener("alpine:init", () => {
    Alpine.data("admin", () => {
      // Leaflet, la gráfica y los temporizadores viven fuera del estado reactivo (Alpine no debe envolverlos)
      let mapa = null;
      let calles = null;                  // calles de OSM (para sugerir la calle de un sensor nuevo)
      let marcaBorrador = null;
      let alArrastrar = null;
      const marcadores = new Map();       // id de plaza → L.Marker
      const lecturas = [];                // últimas lecturas de la placa: { n, t, cm, ocupada }
      let numLectura = 0;
      let dibujoPendiente = false;
      let geometria = null;               // escalas de la gráfica (para el ratón y el teclado)
      let cursorN = null;                 // lectura señalada en la gráfica
      let celda = null;                   // [fila, hora] con el foco en el mapa de calor
      const colaLog = [];                 // notas que llegan con el log en pausa
      const notasLead = new Map();        // id del lead → temporizador del autoguardado
      const cierres = new Map();          // n.º de aviso → temporizador
      let numAviso = 0;
      let esperaReset = null;
      const movil = matchMedia("(max-width: 899px)");
      const reducido = matchMedia("(prefers-reduced-motion: reduce)");
      const hash = location.hash.slice(1);

      return {
        pestana: PESTANAS.includes(hash) ? hash : "resumen",
        conectado: false,
        cargado: false,
        ahora: Date.now(),
        plazas: {},
        resumen: { total: 0, libres: 0, ocupadas: 0, sin_dato: 0 },
        placa: null,              // lo que sabe el público: en directo o virtual
        conexion: null,           // todo sobre la conexión: puerto, handshake, puertos vistos…
        sim: null,
        alertas: { minutos: 5, abiertas: [], recientes: [] },
        cuentaLeads: { nuevo: 0, contactado: 0, reunion: 0, cerrado: 0, total: 0 },
        stats: null,
        cargandoStats: false,
        tip: null,
        // Arduino
        ultima: null,
        hayLecturas: false,
        tipGrafica: null,
        tablaAbierta: false,
        tabla: [],
        enviando: false,
        respuesta: null,
        libre: "",
        verSondeo: true,
        pausado: false,
        pendientesLog: 0,
        buscandoPlaca: false,
        // Plazas
        seleccion: null,
        editando: null,
        errorEdicion: "",
        confirmarBaja: false,
        colocando: false,
        borrador: null,
        errorAlta: "",
        guardando: false,
        siguienteId: "",
        bajas: [],
        filtro: "",
        nombresCalles: [],
        // Simulador
        velocidades: VELOCIDADES,
        velocidadLibre: "",
        confirmarReset: false,
        reseteando: false,
        // Alertas
        minutosAlerta: 5,
        // Leads
        leads: [],
        leadsCargados: false,
        filtroLead: "todos",
        estadosLead: config.estados_lead,
        nuevoLead: null,
        errorLead: "",
        confirmarBorrado: null,
        estadoNotas: {},
        // Avisos flotantes
        avisos: [],

        init() {
          this.$nextTick(() => this.crearMapa());
          Hueco.conectar("/ws/admin", {
            alMensaje: (tipo, datos) => this.alMensaje(tipo, datos),
            alEstado: (abierto) => { this.conectado = abierto; },
            alNoAutorizado: () => location.assign("/admin/entrar"),
          });
          setInterval(() => { this.ahora = Date.now(); }, 5000);
          // El resumen se recalcula cada minuto mientras se está viendo
          setInterval(() => { if (this.pestana === "resumen" && !document.hidden) this.cargarEstadisticas(); }, 60000);
          window.addEventListener("resize", () => this.programarDibujo());
          if (this.pestana === "resumen") this.cargarEstadisticas();
          if (this.pestana === "plazas") this.cargarBajas();
          if (this.pestana === "leads") this.cargarLeads();
        },

        // x-show enseña los elementos en el siguiente fotograma: para medir hay que esperar a ese
        despues(funcion) {
          this.$nextTick(() => requestAnimationFrame(() => requestAnimationFrame(funcion)));
        },

        // ---------- Formatos para la plantilla ----------
        numero,
        porcentaje,
        estadoVisual,
        hace(momento) { return haceTexto(momento, this.ahora); },
        hora(momento) { return momento ? fmtHoraCorta.format(tiempo(momento)) : ""; },
        fecha(momento) { return momento ? fmtFecha.format(tiempo(momento)) : ""; },
        duracion: duracionTexto,
        coordenadas(p) { return p ? `${numero(p.lat, 5)}, ${numero(p.lng, 5)}` : ""; },
        nombreEstado(e) { return ESTADO_LEAD[e] || e; },
        textoEstado(p) {
          return { libre: "Libre", ocupada: "Ocupada", sin: p.estado === "mantenimiento" ? "En mantenimiento" : "Sin dato" }[estadoVisual(p)];
        },
        claseBahia(p) { return "bahia--" + estadoVisual(p) + (p.tipo === "fisico" ? " bahia--fisica" : ""); },

        // ---------- Pestañas ----------
        ir(pestana, enfocar = false) {
          if (!PESTANAS.includes(pestana)) return;
          if (pestana !== "plazas" && (this.colocando || this.borrador)) this.cancelarAlta();
          const cambia = this.pestana !== pestana;
          this.pestana = pestana;
          history.replaceState(null, "", `#${pestana}`);
          if (pestana === "resumen") this.cargarEstadisticas();
          if (pestana === "plazas") this.cargarBajas();
          if (pestana === "leads") this.cargarLeads();
          if (pestana === "arduino") {
            this.despues(() => {
              this.dibujarGrafica();
              this.bajarLog();
            });
          }
          if (cambia) this.aplicarLente();
          // En el móvil, si ya habías bajado, la pestaña nueva empieza arriba (justo bajo las barras fijas)
          if (cambia && !movil.matches) document.getElementById("contenido").scrollTop = 0;
          if (cambia && movil.matches) {
            const tope = document.querySelector(".rail")?.getBoundingClientRect().bottom ?? 0;
            const y = document.getElementById("contenido").getBoundingClientRect().top;
            if (y < tope) window.scrollBy({ top: y - tope });
          }
          if (enfocar) this.$nextTick(() => document.getElementById(`tab-${pestana}`)?.focus());
        },

        teclaPestanas(e) {
          const i = PESTANAS.indexOf(this.pestana);
          const destino = {
            ArrowDown: i + 1, ArrowRight: i + 1, ArrowUp: i - 1, ArrowLeft: i - 1, Home: 0, End: PESTANAS.length - 1,
          }[e.key];
          if (destino === undefined) return;
          e.preventDefault();
          this.ir(PESTANAS[(destino + PESTANAS.length) % PESTANAS.length], true);
        },

        // ---------- Mensajes del servidor ----------
        alMensaje(tipo, datos) {
          switch (tipo) {
            case "snapshot": {
              this.plazas = Object.fromEntries(datos.plazas.map((p) => [p.id, p]));
              this.resumen = datos.resumen;
              this.placa = datos.placa;
              if (this.seleccion && !this.plazas[this.seleccion]) this.deseleccionar();
              this.sincronizarMarcadores();
              if (!this.cargado) {
                this.cargado = true;
                this.despues(() => {
                  this.encuadreInicial();
                  if (this.pestana === "arduino") {
                    this.dibujarGrafica();
                    this.bajarLog();   // el log se llenó con la pestaña aún oculta
                  }
                });
              }
              break;
            }
            case "plaza": this.actualizarPlaza(datos); break;
            case "resumen": this.resumen = datos; break;
            case "placa":
              this.placa = datos;
              this.pintarMarcador(this.plazas[FISICO]);
              break;
            case "admin":
              this.conexion = datos.conexion;
              this.sim = datos.simulador;
              this.fijarAlertas(datos.alertas, false);
              this.cuentaLeads = datos.leads;
              this.cargarNotas(datos.notas);
              break;
            case "conexion":
              this.conexion = datos;
              this.pintarMarcador(this.plazas[FISICO]);
              break;
            case "serie": this.anotar(datos); break;
            case "lectura": this.nuevaLectura(datos); break;
            case "simulador": this.sim = datos; this.pintarTodos(); break;
            case "alertas": this.fijarAlertas(datos, true); break;
            case "leads":
              this.cuentaLeads = datos;
              if (this.leadsCargados) this.cargarLeads();
              break;
            case "lead_nuevo":   // alguien acaba de pedir un piloto desde la landing
              this.avisar({ texto: `Solicitud de piloto: ${datos.ayuntamiento}`, sub: "Está en la pestaña Leads." });
              break;
          }
        },

        actualizarPlaza(p) {
          if (p.estado === "baja") {
            delete this.plazas[p.id];
            marcadores.get(p.id)?.remove();
            marcadores.delete(p.id);
            if (this.seleccion === p.id) this.deseleccionar();
            if (this.pestana === "plazas") this.cargarBajas();
            return;
          }
          const antes = this.plazas[p.id];
          this.plazas[p.id] = p;
          if (!marcadores.has(p.id)) {
            if (mapa) this.crearMarcador(p);
          } else if (!antes || antes.lat !== p.lat || antes.lng !== p.lng) {
            if (!(this.editando && this.seleccion === p.id)) marcadores.get(p.id).setLatLng([p.lat, p.lng]);
          }
          this.pintarMarcador(p);
        },

        // ---------- Resumen ----------
        get activas() { return Object.values(this.plazas).filter((p) => p.estado === "activo"); },
        get idsMudos() { return new Set(this.alertas.abiertas.map((a) => a.sensor_id)); },
        get mudos() {
          const ids = this.idsMudos;
          return Object.values(this.plazas).filter((p) => ids.has(p.id));
        },
        get conSenal() {
          const ids = this.idsMudos;
          return this.activas.filter((p) => !ids.has(p.id)).length;
        },
        get enMantenimiento() { return Object.values(this.plazas).filter((p) => p.estado === "mantenimiento").length; },
        get notaSensores() {
          const partes = [];
          if (this.mudos.length) partes.push(`${this.mudos.length} sin señal`);
          if (this.enMantenimiento) partes.push(`${this.enMantenimiento} en mantenimiento`);
          return partes.join(" · ");
        },
        get pctOcupacion() {
          const conDato = this.resumen.libres + this.resumen.ocupadas;
          return conDato ? Math.round((this.resumen.ocupadas / conDato) * 100) : null;
        },
        get textoConDato() {
          const r = this.resumen;
          const conDato = r.libres + r.ocupadas;
          return `${r.ocupadas} ocupadas de ${conDato} con dato` + (r.sin_dato ? ` · ${r.sin_dato} sin dato` : "");
        },
        // Qué cuenta la cifra de ahora: las plazas simuladas y la física (real solo con la placa en directo)
        get simuladasActivas() { return this.activas.filter((p) => p.tipo !== "fisico").length; },
        get resumenSimulado() {
          const fisica = this.activas.some((p) => p.tipo === "fisico");
          return this.simuladasActivas > 0 || (fisica && this.estadoPlaca !== "directo");
        },
        get textoComposicion() {
          const n = this.simuladasActivas;
          const fisica = this.activas.find((p) => p.tipo === "fisico");
          const partes = [];
          if (n) partes.push(n === 1 ? "1 plaza simulada" : `${n} plazas simuladas`);
          if (fisica) {
            partes.push(this.estadoPlaca === "directo" ? `${fisica.id} en directo`
              : `${fisica.id} (${this.textoEstadoPlaca.toLowerCase()})`);
          }
          return partes.join(" y ");
        },
        get textoReparto() {
          const r = this.resumen;
          return `${r.libres} libres, ${r.ocupadas} ocupadas y ${r.sin_dato} sin dato`;
        },
        get textoVentana() {
          const h = this.stats?.historial;
          if (!h) return "";
          const dias = Math.max(1, Math.round((tiempo(h.hasta) - tiempo(h.desde)) / 86400000));
          return dias === 1 ? "Último día del historial" : `Últimos ${dias} días del historial`;
        },
        get notaFisico() {
          const f = this.stats?.fisico;
          if (!f) return "";
          if (!f.cambios) return "Ninguno todavía: solo cuentan los de la placa real conectada.";
          return `${numero(f.cambios)} en total · el último, ${this.hace(f.ultimo)}`;
        },

        async cargarEstadisticas() {
          if (this.cargandoStats) return;
          this.cargandoStats = true;
          try {
            this.stats = await api("GET", "/admin/api/estadisticas");
          } catch (e) {
            this.avisarError(e);
          } finally {
            this.cargandoStats = false;
          }
        },

        // Mapa de calor: las filas del historial y, al final, la media de cada hora
        get calor() {
          const h = this.stats?.historial;
          if (!h) return [];
          return [...h.calor, { dia: "media", etiqueta: "Media", valores: h.perfil, media: true }];
        },
        claseCalor(v) {
          if (v == null) return "calor__celda calor__celda--nada";
          return `calor__celda calor__celda--${1 + Math.min(4, Math.floor(v * 5))}`;
        },
        textoCelda(v) { return v == null ? "sin datos" : `${Math.round(v * 100)} %`; },

        mostrarTipCalor(td) {
          const f = Number(td?.dataset.f);
          const h = Number(td?.dataset.h);
          const fila = this.calor[f];
          if (!fila || Number.isNaN(h)) return;
          const marco = this.$refs.marcoCalor.getBoundingClientRect();
          const caja = td.getBoundingClientRect();
          const tramo = `${h}–${h + 1} h`;
          this.tip = {
            x: Math.min(Math.max(caja.left + caja.width / 2 - marco.left, 70), marco.width - 70),
            y: caja.top - marco.top - 6,
            valor: fila.valores[h] == null ? "Sin datos" : `${Math.round(fila.valores[h] * 100)} % ocupada`,
            cuando: fila.media ? `Media de esos días · ${tramo}` : `${fila.etiqueta} · ${tramo}`,
          };
        },
        tipCalor(e) {
          const td = e.target.closest("td");
          if (td) this.mostrarTipCalor(td);
          else this.tip = null;
        },
        ocultarTip() {
          this.tip = null;
          this.$refs.tablaCalor?.querySelector(".calor__celda--foco")?.classList.remove("calor__celda--foco");
        },
        enfocarCalor() {
          if (!celda) celda = [Math.max(0, this.calor.length - 2), new Date().getHours()];
          this.marcarCelda();
        },
        teclaCalor(e) {
          if (!celda) return;
          const mover = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }[e.key];
          if (e.key === "Home") celda[1] = 0;
          else if (e.key === "End") celda[1] = 23;
          else if (mover) {
            celda = [Math.min(Math.max(celda[0] + mover[0], 0), this.calor.length - 1), Math.min(Math.max(celda[1] + mover[1], 0), 23)];
          } else if (e.key === "Escape") { this.ocultarTip(); return; } else return;
          e.preventDefault();
          this.marcarCelda();
        },
        marcarCelda() {
          const tabla = this.$refs.tablaCalor;
          tabla?.querySelector(".calor__celda--foco")?.classList.remove("calor__celda--foco");
          const td = tabla?.querySelector(`td[data-f="${celda[0]}"][data-h="${celda[1]}"]`);
          if (!td) return;
          td.classList.add("calor__celda--foco");
          this.mostrarTipCalor(td);
        },

        // ---------- Arduino ----------
        get estadoPlaca() {
          const c = this.conexion;
          if (!c) return this.placa?.en_directo ? "directo" : this.placa?.virtual ? "virtual" : "buscando";
          if (c.en_directo) return "directo";
          if (c.virtual) return "virtual";
          if (c.conexion === "real" && c.sin_senal) return "sin_senal";
          if (c.conexion === "sin_placa") return "sin_placa";
          return "buscando";
        },
        get textoEstadoPlaca() {
          return { directo: "EN DIRECTO", virtual: "VIRTUAL", sin_senal: "SIN SEÑAL", sin_placa: "SIN PLACA", buscando: "BUSCANDO" }[this.estadoPlaca];
        },
        get claseEstadoPlaca() {
          return { directo: "estado-placa--directo", virtual: "estado-placa--virtual" }[this.estadoPlaca] || "";
        },
        get textoTipoFisico() { return `Arduino · ${this.textoEstadoPlaca}`; },
        get textoPuerto() {
          const c = this.conexion;
          if (!c) return "—";
          if (c.virtual) return "Placa virtual (imita el sketch, sin USB)";
          if (c.puerto) return `${c.puerto.dispositivo} · ${c.puerto.descripcion}`;
          if (c.probando) return `Probando ${c.probando}…`;
          return c.puerto_configurado ? `${c.puerto_configurado} (configurado), sin placa` : "Ninguno";
        },
        get htmlHandshake() {
          const c = this.conexion;
          const ack = '<code class="cifras">ACK;BOARD=HUECO</code>';
          if (c?.conexion === "real") return `${ack} · OK`;
          if (c?.virtual) return `${ack} · OK, de la placa virtual`;
          return "Todavía no";
        },
        get textoModo() {
          return {
            auto: "Automático: la placa real si está; si no, la virtual",
            real: "Solo la placa real",
            virtual: "Solo la virtual (no toca los puertos)",
          }[this.conexion?.modo] || "—";
        },
        textoEstadoPuerto(pu) {
          if (pu.estado === "conectada") return "conectada";
          if (pu.estado === "probando") return "probando…";
          if (pu.estado === "sin_probar") return "sin probar";
          return pu.aviso || pu.estado.replaceAll("_", " ");
        },

        get estadoLectura() {
          if (!this.ultima || this.estadoPlaca === "sin_senal") return "sin";
          return this.ultima.ocupada ? "ocupada" : "libre";
        },
        get cifraDistancia() {
          if (!this.ultima || this.ultima.sinEco) return null;
          return this.ultima.cm;
        },
        get textoDistancia() {
          if (!this.ultima) return "sin lectura";
          return this.ultima.sinEco ? "sin eco" : `${this.ultima.cm} cm`;
        },
        get anchoDistancia() {
          const cm = this.ultima?.cm;
          return cm ? (Math.min(cm, ESCALA_CM) / ESCALA_CM) * 100 : 0;
        },
        get textoLectura() {
          return { libre: "Libre", ocupada: "Ocupada", sin: "Sin lectura" }[this.estadoLectura];
        },
        get notaLectura() {
          if (!this.ultima) return "Esperando a la placa…";
          const fuente = this.ultima.virtual ? "placa virtual" : "lo decide el Arduino";
          const eco = this.ultima.sinEco ? "sin eco · " : "";
          return `${eco}OCUPADA:${this.ultima.ocupada ? 1 : 0} · ${fuente}`;
        },

        nuevaLectura(d) {
          const ahora = Date.now();
          lecturas.push({ n: ++numLectura, t: ahora, cm: d.distancia_cm, ocupada: d.ocupada });
          while (lecturas.length && lecturas[0].t < ahora - VENTANA_MS - 2000) lecturas.shift();
          this.ultima = { cm: d.distancia_cm, ocupada: d.ocupada, sinEco: d.sin_eco, virtual: d.virtual };
          this.hayLecturas = true;
          this.programarDibujo();
          if (this.tablaAbierta) this.refrescarTabla();
        },

        refrescarTabla() {
          if (!this.tablaAbierta) return;
          this.tabla = lecturas.slice(-120).reverse().map((l) => ({
            n: l.n, hora: fmtHora.format(l.t),
            cm: l.cm == null ? "—" : l.cm === 0 ? "sin eco" : `${l.cm} cm`,
            ocupada: l.ocupada ? "sí" : "no",
          }));
        },

        programarDibujo() {
          if (dibujoPendiente || this.pestana !== "arduino") return;
          dibujoPendiente = true;
          requestAnimationFrame(() => this.dibujarGrafica());
        },

        // Gráfica de los últimos 60 s: línea de distancia, bandas mientras OCUPADA=1 y la línea del umbral
        dibujarGrafica() {
          dibujoPendiente = false;
          const svg = this.$refs.grafica;
          if (!svg || this.pestana !== "arduino" || !svg.clientWidth) return;
          if (!svg._partes) {
            svg._partes = {
              rejilla: nodo("g", { class: "g-rejilla" }, svg),
              bandas: nodo("g", { class: "g-bandas" }, svg),
              umbral: nodo("line", { class: "g-umbral" }, svg),
              umbralTexto: nodo("text", { class: "g-umbral-texto" }, svg),
              linea: nodo("path", { class: "g-linea" }, svg),
              ecos: nodo("g", { class: "g-ecos" }, svg),
              cursor: nodo("line", { class: "g-cursor" }, svg),
              marca: nodo("circle", { class: "g-marca", r: 4.5 }, svg),
              punto: nodo("circle", { class: "g-punto", r: 4.5 }, svg),
              ejes: nodo("g", { class: "g-ejes" }, svg),
            };
          }
          const partes = svg._partes;
          const ancho = svg.clientWidth;
          const alto = svg.clientHeight;
          const m = { izq: 40, der: 12, arr: 12, abj: 24 };
          const w = ancho - m.izq - m.der;
          const h = alto - m.arr - m.abj;
          const fin = Date.now();
          const inicio = fin - VENTANA_MS;
          // Escala vertical: la menor (100, 150, 200 o 300 cm) en la que cabe el último minuto, para que
          // se lean los cambios pequeños; la línea de los 40 cm siempre queda a la vista
          const maximo = lecturas.reduce((mx, l) => (l.t >= inicio - 1000 && l.cm ? Math.max(mx, l.cm) : mx), 0);
          const techo = [100, 150, 200, 300].find((v) => v >= maximo * 1.08 && v < ESCALA_CM) ?? ESCALA_CM;
          const x = (t) => m.izq + Math.max(0, Math.min(1, (t - inicio) / VENTANA_MS)) * w;
          const y = (cm) => m.arr + (1 - Math.min(cm, techo) / techo) * h;
          svg.setAttribute("viewBox", `0 0 ${ancho} ${alto}`);

          // Rejilla y ejes: solo cambian si cambia el tamaño
          const clave = `${ancho}x${alto}x${techo}`;
          if (partes.clave !== clave) {
            partes.clave = clave;
            partes.rejilla.textContent = "";
            partes.ejes.textContent = "";
            const marcas = { 100: [0, 50, 100], 150: [0, 50, 100, 150] }[techo] || [0, 100, 200, 300].filter((v) => v <= techo);
            for (const cm of marcas) {
              nodo("line", { x1: m.izq, x2: ancho - m.der, y1: y(cm), y2: y(cm) }, partes.rejilla);
              nodo("text", { x: m.izq - 8, y: y(cm) + 4, "text-anchor": "end" }, partes.ejes).textContent = cm;
            }
            [["−60 s", m.izq, "start"], ["−30 s", m.izq + w / 2, "middle"], ["ahora", ancho - m.der, "end"]].forEach(([texto, px, ancla]) => {
              nodo("text", { x: px, y: alto - 6, "text-anchor": ancla }, partes.ejes).textContent = texto;
            });
            partes.umbral.setAttribute("x1", m.izq);
            partes.umbral.setAttribute("x2", ancho - m.der);
            partes.umbral.setAttribute("y1", y(UMBRAL_CM));
            partes.umbral.setAttribute("y2", y(UMBRAL_CM));
            partes.umbralTexto.setAttribute("x", ancho - m.der - 2);
            partes.umbralTexto.setAttribute("y", y(UMBRAL_CM) - 6);
            partes.umbralTexto.setAttribute("text-anchor", "end");
            partes.umbralTexto.textContent = `${UMBRAL_CM} cm`;
          }

          // Bandas: mientras el Arduino dice OCUPADA=1
          partes.bandas.textContent = "";
          let desde = null;
          lecturas.forEach((l, i) => {
            if (l.ocupada && desde === null) desde = l.t;
            const siguiente = lecturas[i + 1];
            if (desde !== null && (!siguiente || !siguiente.ocupada)) {
              const hasta = siguiente ? siguiente.t : fin;
              const x0 = x(desde);
              const x1 = x(hasta);
              if (x1 > x0) nodo("rect", { x: x0, y: m.arr, width: x1 - x0, height: h }, partes.bandas);
              desde = null;
            }
          });

          // Línea: se corta en las lecturas sin eco (0) y en los huecos de más de 1,5 s
          let d = "";
          let anterior = null;
          partes.ecos.textContent = "";
          for (const l of lecturas) {
            if (l.t < inicio - 1000) { anterior = null; continue; }
            if (!l.cm) {
              if (l.cm === 0) nodo("line", { x1: x(l.t), x2: x(l.t), y1: y(0), y2: y(0) - 7 }, partes.ecos);
              anterior = null;
              continue;
            }
            d += `${anterior && l.t - anterior.t < 1500 ? "L" : "M"}${x(l.t).toFixed(1)},${y(l.cm).toFixed(1)}`;
            anterior = l;
          }
          partes.linea.setAttribute("d", d);
          const ultimo = [...lecturas].reverse().find((l) => l.cm);
          partes.punto.style.display = ultimo ? "" : "none";
          if (ultimo) {
            partes.punto.setAttribute("cx", x(ultimo.t));
            partes.punto.setAttribute("cy", y(ultimo.cm));
          }
          geometria = { x, y, m, w, h, inicio };
          this.pintarCursor();
        },

        // La lectura señalada (ratón o teclado): línea vertical, punto y la cifra
        pintarCursor() {
          const partes = this.$refs.grafica?._partes;
          if (!partes || !geometria) return;
          const l = cursorN != null ? lecturas.find((x) => x.n === cursorN) : null;
          if (!l) {
            partes.cursor.style.display = partes.marca.style.display = "none";
            this.tipGrafica = null;
            return;
          }
          const { x, y, m, h } = geometria;
          partes.cursor.style.display = "";
          partes.cursor.setAttribute("x1", x(l.t));
          partes.cursor.setAttribute("x2", x(l.t));
          partes.cursor.setAttribute("y1", m.arr);
          partes.cursor.setAttribute("y2", m.arr + h);
          partes.marca.style.display = l.cm ? "" : "none";
          if (l.cm) {
            partes.marca.setAttribute("cx", x(l.t));
            partes.marca.setAttribute("cy", y(l.cm));
          }
          const segundos = Math.round((Date.now() - l.t) / 1000);
          this.tipGrafica = {
            x: Math.min(Math.max(x(l.t), 70), this.$refs.grafica.clientWidth - 70),
            y: l.cm ? y(l.cm) - 12 : y(0) - 12,
            valor: l.cm == null ? "sin lectura" : l.cm === 0 ? "sin eco" : `${l.cm} cm`,
            cuando: `${segundos ? `hace ${segundos} s` : "ahora"} · ${l.ocupada ? "ocupada" : "libre"}`,
          };
        },
        senalarGrafica(e) {
          if (!geometria || !lecturas.length) return;
          const caja = this.$refs.grafica.getBoundingClientRect();
          const t = geometria.inicio + ((e.clientX - caja.left - geometria.m.izq) / geometria.w) * VENTANA_MS;
          let cercana = lecturas[0];
          for (const l of lecturas) if (Math.abs(l.t - t) < Math.abs(cercana.t - t)) cercana = l;
          cursorN = cercana.n;
          this.pintarCursor();
        },
        soltarGrafica() {
          cursorN = null;
          this.pintarCursor();
        },
        teclaGrafica(e) {
          if (!lecturas.length) return;
          let i = lecturas.findIndex((l) => l.n === cursorN);
          if (e.key === "ArrowLeft") i = i < 0 ? lecturas.length - 1 : Math.max(0, i - 1);
          else if (e.key === "ArrowRight") i = i < 0 ? lecturas.length - 1 : Math.min(lecturas.length - 1, i + 1);
          else if (e.key === "Home") i = 0;
          else if (e.key === "End") i = lecturas.length - 1;
          else if (e.key === "Escape") { this.soltarGrafica(); return; } else return;
          e.preventDefault();
          cursorN = lecturas[i].n;
          this.pintarCursor();
        },

        async enviar(caracter) {
          if (this.enviando || !caracter) return;
          this.enviando = true;
          try {
            this.respuesta = await api("POST", "/admin/api/placa/comando", { comando: caracter });
          } catch (e) {
            this.respuesta = { comando: caracter, linea: null, error: e.message };
          } finally {
            this.enviando = false;
          }
        },
        traducir(r) {
          let texto = r.ok || r.linea ? r.descripcion : r.descripcion || "sin respuesta";
          texto = texto.charAt(0).toUpperCase() + texto.slice(1);
          if (r.descartadas?.length) texto += ` · descartadas (llegaron tarde): ${r.descartadas.join(", ")}`;
          return texto;
        },

        async buscarPlaca() {
          if (this.buscandoPlaca) return;
          this.buscandoPlaca = true;
          try {
            this.conexion = await api("POST", "/admin/api/placa/buscar");
            this.avisar({ texto: "Buscando la placa", sub: "Se vuelven a probar todos los puertos USB." });
          } catch (e) {
            this.avisarError(e);
          } finally {
            setTimeout(() => { this.buscandoPlaca = false; }, 1500);
          }
        },

        // Mano virtual (solo con la placa virtual): lo que «mide» su sensor; null = coches automáticos.
        // La lee del servidor, así que también se ve si se ha cambiado desde el modo pitch (tecla M).
        get mano() { return this.conexion?.mano_cm ?? null; },
        async ponerMano(cm) {
          try {
            await api("POST", "/admin/api/placa/virtual", { distancia_cm: cm });
            this.conexion = { ...this.conexion, mano_cm: cm };
          } catch (e) {
            this.avisarError(e);
          }
        },

        // ---------- Log serie ----------
        cargarNotas(notas) {
          const lista = this.$refs.log;
          if (!lista) return;
          lista.textContent = "";
          colaLog.length = 0;
          this.pendientesLog = 0;
          const fragmento = document.createDocumentFragment();
          notas.slice(-MAX_LOG).forEach((n) => fragmento.appendChild(lineaLog(n)));
          lista.appendChild(fragmento);
          lista.scrollTop = lista.scrollHeight;
        },
        anotar(nota) {
          if (this.pausado) {
            colaLog.push(nota);
            if (colaLog.length > MAX_LOG) colaLog.shift();
            this.pendientesLog = colaLog.length;
            return;
          }
          const lista = this.$refs.log;
          if (!lista) return;
          const abajo = lista.scrollHeight - lista.scrollTop - lista.clientHeight < 32;
          lista.appendChild(lineaLog(nota));
          while (lista.childElementCount > MAX_LOG) lista.firstElementChild.remove();
          if (abajo) lista.scrollTop = lista.scrollHeight;
        },
        bajarLog() {
          const lista = this.$refs.log;
          if (lista) lista.scrollTop = lista.scrollHeight;
        },
        alternarPausa() {
          this.pausado = !this.pausado;
          if (this.pausado) return;
          const pendientes = colaLog.splice(0);
          this.pendientesLog = 0;
          pendientes.forEach((n) => this.anotar(n));
          this.bajarLog();
        },

        // ---------- Plano: la mesa de trabajo ----------
        crearMapa() {
          const { centro, zoom } = config.barrio;
          mapa = L.map(this.$refs.lienzo, {
            center: [centro.lat, centro.lng], zoom, minZoom: 14, maxZoom: 19,
            zoomControl: false, attributionControl: false, zoomSnap: 0.25, wheelPxPerZoomLevel: 100,
          });
          L.control.attribution({ position: "bottomright", prefix: false }).addTo(mapa);
          L.control.zoom({ position: "bottomright", zoomInTitle: "Acercar", zoomOutTitle: "Alejar" }).addTo(mapa);
          const VerTodo = L.Control.extend({
            onAdd: () => {
              const boton = L.DomUtil.create("button", "boton-icono plano-admin__ver-todo");
              boton.type = "button";
              boton.title = "Ver todas las plazas";
              boton.setAttribute("aria-label", "Ver todas las plazas");
              boton.innerHTML = ICONO_ENCUADRE;
              L.DomEvent.disableClickPropagation(boton);
              L.DomEvent.on(boton, "click", () => this.verTodo());
              return boton;
            },
          });
          new VerTodo({ position: "bottomright" }).addTo(mapa);
          mapa.on("click", (e) => this.alClicMapa(e));
          mapa.on("moveend", () => this.pintarMarcador(this.plazas[FISICO]));
          Hueco.dibujarPlano(mapa, {
            centro: config.barrio.punto_partida,
            callesConPlazas: () => new Set(Object.values(this.plazas).map((p) => p.calle)),
          }).then((features) => {
            calles = features;
            if (features) {
              this.nombresCalles = [...new Set(features.map((f) => f.properties.nombre))].sort((a, b) => a.localeCompare(b, "es"));
            }
          });
          new ResizeObserver(() => mapa.invalidateSize()).observe(this.$refs.lienzo);
          if (this.cargado) {   // la foto del servidor llegó antes que el mapa
            this.sincronizarMarcadores();
            this.encuadreInicial();
          }
        },

        crearMarcador(p) {
          const marca = L.marker([p.lat, p.lng], {
            icon: L.divIcon({ className: "pm-envoltorio", iconSize: [28, 28], html: Hueco.htmlMarcador(p.tipo === "fisico") }),
            keyboard: false, riseOnHover: true,
          });
          marca.bindTooltip(() => this.textoTooltip(this.plazas[p.id]), { direction: "top", offset: [0, -10], opacity: 1 });
          marca.on("click", () => { if (!this.colocando) this.seleccionar(p.id); });
          marca.addTo(mapa);
          // La lista de la pestaña Plazas es el camino accesible: los puntos se ocultan a los lectores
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
          }
          this.pintarTodos();
        },

        // ¿Se ve encendida con la lente de la pestaña actual?
        enLente(p, mudos) {
          if (this.pestana === "arduino") return p.id === FISICO;
          if (this.pestana === "alertas") return mudos.has(p.id);
          return true;
        },

        pintarMarcador(p, mudos = this.idsMudos) {
          const marca = p && marcadores.get(p.id);
          const el = marca?.getElement()?.firstElementChild;
          if (!el) return;
          let clases = "pm pm--" + estadoVisual(p);
          if (p.tipo === "fisico") clases += " pm--fisica";
          if (this.seleccion === p.id) clases += " pm--elegida";
          if (mudos.has(p.id)) clases += " pm--muda";
          if (!this.enLente(p, mudos) && this.seleccion !== p.id) clases += " pm--apagada";  // la elegida, siempre a la vista
          el.className = clases;
          marca.setZIndexOffset(this.seleccion === p.id ? 1000 : p.tipo === "fisico" ? 500 : 0);
          if (p.tipo === "fisico") {
            const chip = el.querySelector(".pm__chip");
            chip.lastElementChild.textContent = `${p.id} · ${this.textoEstadoPlaca}`;
            // A la izquierda si cabe; si no, a la derecha
            const x = mapa.latLngToContainerPoint([p.lat, p.lng]).x;
            const estado = this.estadoPlaca;
            chip.className = "pm__chip" + (x < chip.offsetWidth + 34 ? " pm__chip--derecha" : "")
              + (estado === "directo" ? " pm__chip--directo" : estado === "virtual" ? " pm__chip--virtual" : "");
          }
        },

        pintarTodos() {
          const mudos = this.idsMudos;
          for (const p of Object.values(this.plazas)) this.pintarMarcador(p, mudos);
        },

        textoTooltip(p) {
          if (!p) return "";
          let html = `<b>${escapar(p.id)}</b> · ${escapar(this.textoEstado(p))}<br><small>${escapar(p.calle)}</small>`;
          if (this.idsMudos.has(p.id)) html += `<br><small>Sin señal desde hace más de ${escapar(this.alertas.minutos)} min</small>`;
          return html;
        },

        get clasePlano() {
          let clases = "";
          if (this.colocando) clases += " plano-admin--mira";
          if (this.sel) clases += " plano-admin--con-ficha";
          return clases.trim();
        },
        get textoLente() {
          if (this.colocando && !this.borrador) return "Haz clic en una calle para colocar el sensor";
          if (this.pestana === "arduino") return `Lente: solo ${FISICO}, la plaza del Arduino`;
          if (this.pestana === "alertas") {
            const n = this.mudos.length;
            return n ? `Lente: ${n === 1 ? "1 sensor" : `${n} sensores`} sin señal` : "Lente: ningún sensor sin señal";
          }
          return "";
        },

        aplicarLente(mover = true) {
          this.pintarTodos();
          if (!mover || !mapa) return;
          if (this.pestana === "arduino" && this.plazas[FISICO]) this.volarA([this.plazas[FISICO]], 18);
          else if (this.pestana === "alertas" && this.mudos.length) this.volarA(this.mudos, 18);
          else if (this.pestana === "resumen" && !this.sel) this.verTodo();   // el resumen es la vista de conjunto
        },

        relleno() {
          if (movil.matches) return { paddingTopLeft: [24, 48], paddingBottomRight: [24, 24] };
          return { paddingTopLeft: [48, 64], paddingBottomRight: [this.sel ? 400 : 64, 48] };
        },
        volarA(puntos, maxZoom, animar = true) {
          if (!mapa || !puntos.length) return;
          const limites = L.latLngBounds(puntos.map((p) => [p.lat, p.lng]));
          const opciones = { ...this.relleno(), maxZoom };
          if (animar && !reducido.matches) mapa.flyToBounds(limites, { ...opciones, duration: 0.7 });
          else mapa.fitBounds(limites, { ...opciones, animate: false });
        },
        verTodo(animar = true) { this.volarA(Object.values(this.plazas), 17, animar); },
        // Al abrir el panel: la lente de la pestaña (si tiene) o todas las plazas
        encuadreInicial() {
          if (this.pestana === "arduino" || this.pestana === "alertas") this.aplicarLente();
          else this.verTodo(false);
        },

        alClicMapa(e) {
          if (this.colocando) { this.ponerBorrador(e.latlng); return; }
          if (!this.editando) this.deseleccionar();
        },

        // ---------- Plazas: elegir, editar, dar de alta y de baja ----------
        get sel() { return this.seleccion ? this.plazas[this.seleccion] || null : null; },
        get sensoresFiltrados() {
          const filtro = normalizar(this.filtro.trim());
          return Object.values(this.plazas)
            .filter((p) => !filtro || normalizar(`${p.id} ${p.calle}`).includes(filtro))
            .sort((a, b) => a.id.localeCompare(b.id, "es", { numeric: true }));
        },
        datoSensor(p) {
          if (this.idsMudos.has(p.id)) return "sin señal";
          if (p.estado === "mantenimiento") return "mantenimiento";
          if (p.tipo === "fisico") return `Arduino · ${this.textoEstadoPlaca.toLowerCase()}`;
          return p.bateria_pct == null ? "" : `${p.bateria_pct} %${p.cargando ? " · cargando" : ""}`;
        },
        textoEnergia(p) {
          if (p.tipo === "fisico") return "USB del portátil (prototipo)";
          if (p.bateria_pct == null) return "—";
          return `${p.bateria_pct} % de batería · ${p.cargando ? "cargando con la placa solar" : "sin carga solar ahora"} (simulado)`;
        },

        seleccionar(id, volar = false) {
          if (!this.plazas[id]) return;
          if (this.editando) this.cancelarEdicion();
          const antes = this.seleccion;
          this.seleccion = id;
          this.confirmarBaja = false;
          if (antes) this.pintarMarcador(this.plazas[antes]);
          this.pintarMarcador(this.plazas[id]);
          if (volar) {
            if (movil.matches) this.$refs.lienzo.scrollIntoView({ behavior: reducido.matches ? "auto" : "smooth", block: "start" });
            this.despues(() => this.volarA([this.plazas[id]], 18));
          }
        },
        deseleccionar() {
          if (this.editando) this.cancelarEdicion();
          const antes = this.seleccion;
          this.seleccion = null;
          this.confirmarBaja = false;
          if (antes) this.pintarMarcador(this.plazas[antes]);
        },

        editar() {
          const p = this.sel;
          if (!p) return;
          this.editando = { calle: p.calle, lat: p.lat, lng: p.lng, estado: p.estado };
          this.errorEdicion = "";
          this.confirmarBaja = false;
          const marca = marcadores.get(p.id);
          if (!marca?.dragging) return;
          marca.dragging.enable();
          alArrastrar = () => {
            const punto = marca.getLatLng();
            this.editando.lat = redondear(punto.lat);
            this.editando.lng = redondear(punto.lng);
          };
          marca.on("dragend", alArrastrar);
        },
        soltarArrastre() {
          const marca = this.seleccion && marcadores.get(this.seleccion);
          if (!marca) return;
          marca.dragging?.disable();
          if (alArrastrar) marca.off("dragend", alArrastrar);
          alArrastrar = null;
        },
        moverEdicion() {
          const marca = marcadores.get(this.seleccion);
          const { lat, lng } = this.editando || {};
          if (marca && Number.isFinite(lat) && Number.isFinite(lng)) marca.setLatLng([lat, lng]);
        },
        cancelarEdicion() {
          this.soltarArrastre();
          const p = this.sel;
          if (p) marcadores.get(p.id)?.setLatLng([p.lat, p.lng]);
          this.editando = null;
          this.errorEdicion = "";
        },
        async guardarEdicion() {
          const p = this.sel;
          if (!p || !this.editando || this.guardando) return;
          const cambios = { calle: this.editando.calle.trim(), lat: this.editando.lat, lng: this.editando.lng };
          if (p.tipo !== "fisico") cambios.estado = this.editando.estado;
          this.guardando = true;
          try {
            await api("PATCH", `/admin/api/sensores/${encodeURIComponent(p.id)}`, cambios);
            this.soltarArrastre();
            this.editando = null;
            this.avisar({ texto: `${p.id} guardado`, sub: cambios.calle });
          } catch (e) {
            this.errorEdicion = e.message;
          } finally {
            this.guardando = false;
          }
        },
        async darDeBaja() {
          const p = this.sel;
          if (!p) return;
          try {
            await api("PATCH", `/admin/api/sensores/${encodeURIComponent(p.id)}`, { estado: "baja" });
            this.soltarArrastre();
            this.editando = null;
            this.deseleccionar();
            this.avisar({ texto: `${p.id} dado de baja`, sub: "Está en «Dados de baja», en la pestaña Plazas." });
            this.cargarBajas();
          } catch (e) {
            this.errorEdicion = e.message;
          }
        },
        async reactivar(id) {
          try {
            await api("PATCH", `/admin/api/sensores/${encodeURIComponent(id)}`, { estado: "activo" });
            this.avisar({ texto: `${id} vuelve a estar activo` });
            await this.cargarBajas();
            this.despues(() => this.seleccionar(id, true));
          } catch (e) {
            this.avisarError(e);
          }
        },
        async cargarBajas() {
          try {
            const datos = await api("GET", "/admin/api/sensores");
            this.bajas = datos.bajas;
            this.siguienteId = datos.siguiente_id;
          } catch (e) {
            this.avisarError(e);
          }
        },

        empezarAlta() {
          this.deseleccionar();
          this.colocando = true;
          this.errorAlta = "";
          this.cargarBajas();   // trae también el siguiente ID libre
          if (movil.matches) this.$refs.lienzo.scrollIntoView({ behavior: reducido.matches ? "auto" : "smooth", block: "start" });
        },
        ponerBorrador(punto) {
          const sugerida = calleMasCercana(calles, punto);
          if (!this.borrador) {
            this.borrador = { id: this.siguienteId, calle: sugerida, sugerida, lat: redondear(punto.lat), lng: redondear(punto.lng), estado: "activo" };
            marcaBorrador = L.marker(punto, {
              draggable: true, keyboard: false, zIndexOffset: 1200,
              icon: L.divIcon({ className: "pm-envoltorio", iconSize: [28, 28], html: '<div class="pm pm--nuevo"><span class="pm__forma"></span></div>' }),
            }).addTo(mapa);
            marcaBorrador.on("dragend", () => this.ponerBorrador(marcaBorrador.getLatLng()));
            this.despues(() => document.querySelector(".formulario input")?.focus({ preventScroll: true }));
            return;
          }
          // Se mueve el punto: la calle sugerida se actualiza si no se ha escrito otra a mano
          marcaBorrador.setLatLng(punto);
          Object.assign(this.borrador, { lat: redondear(punto.lat), lng: redondear(punto.lng) });
          if (this.borrador.calle === this.borrador.sugerida) this.borrador.calle = sugerida;
          this.borrador.sugerida = sugerida;
        },
        cancelarAlta() {
          marcaBorrador?.remove();
          marcaBorrador = null;
          this.borrador = null;
          this.colocando = false;
          this.errorAlta = "";
        },
        async guardarAlta() {
          if (!this.borrador || this.guardando) return;
          const b = this.borrador;
          this.guardando = true;
          this.errorAlta = "";
          try {
            const nueva = await api("POST", "/admin/api/sensores", {
              id: b.id.trim() || null, calle: b.calle.trim(), lat: b.lat, lng: b.lng, estado: b.estado,
            });
            this.cancelarAlta();
            this.actualizarPlaza(nueva);
            this.seleccionar(nueva.id);
            this.avisar({ texto: `${nueva.id} dado de alta`, sub: `${nueva.calle} · plaza simulada` });
            this.cargarBajas();
          } catch (e) {
            this.errorAlta = e.message;
          } finally {
            this.guardando = false;
          }
        },

        async forzar(id, ocupada) {
          try {
            await api("POST", `/admin/api/sensores/${encodeURIComponent(id)}/forzar`, { ocupada });
          } catch (e) {
            this.avisarError(e);
          }
        },
        async fallo(id, fallo) {
          try {
            this.sim = await api("POST", `/admin/api/sensores/${encodeURIComponent(id)}/fallo`, { fallo });
            this.pintarTodos();
            this.avisar(fallo
              ? { texto: `${id} deja de dar señal (simulado)`, sub: `La alerta salta si sigue así ${this.alertas.minutos} min.` }
              : { texto: `${id} reparado`, sub: "Vuelve a dar señal." });
          } catch (e) {
            this.avisarError(e);
          }
        },

        // ---------- Simulador ----------
        get textoSimCorto() {
          if (!this.sim) return "Simulador";
          return this.sim.activo ? `Simulador ×${numero(this.sim.velocidad)}` : "Simulador en pausa";
        },
        get textoVelocidad() {
          const v = this.sim?.velocidad;
          if (!v) return "";
          return v === 1 ? "A la velocidad de la calle: 1 minuto real es 1 minuto simulado."
            : `1 minuto real equivale a ${numero(v)} minutos simulados.`;
        },
        async simular(cambios) {
          if (cambios.velocidad !== undefined && !(cambios.velocidad >= config.velocidad.min && cambios.velocidad <= config.velocidad.max)) {
            this.avisarError(new Error(`La velocidad va de ${config.velocidad.min} a ${config.velocidad.max}.`));
            return;
          }
          try {
            this.sim = await api("POST", "/admin/api/simulador", cambios);
            if (cambios.velocidad !== undefined) this.velocidadLibre = "";
          } catch (e) {
            this.avisarError(e);
          }
        },
        async alAzar(ocupada) {
          try {
            const p = await api("POST", "/admin/api/simulador/azar", { ocupada });
            this.avisar({
              texto: `${p.id}, ${ocupada ? "ocupada" : "libre"}`, sub: p.calle, marca: ocupada ? "ocupada" : "libre",
              boton: "Ver", accion: () => this.seleccionar(p.id, true),
            });
          } catch (e) {
            this.avisarError(e);
          }
        },
        pedirReset() {
          this.confirmarReset = true;
          clearTimeout(esperaReset);
          esperaReset = setTimeout(() => { if (!this.reseteando) this.confirmarReset = false; }, 10000);
        },
        async resetear() {
          if (this.reseteando) return;
          this.reseteando = true;
          try {
            const r = await api("POST", "/admin/api/demo/reset");
            this.avisar({ texto: "Demo reseteada", sub: `${numero(r.eventos)} cambios simulados nuevos en el historial.` });
            this.cargarEstadisticas();
          } catch (e) {
            this.avisarError(e);
          } finally {
            this.reseteando = false;
            this.confirmarReset = false;
          }
        },

        // ---------- Alertas ----------
        get textoAlertasCorto() {
          const n = this.alertas.abiertas.length;
          return n ? `${n} ${n === 1 ? "alerta" : "alertas"}` : "Sin alertas";
        },
        fijarAlertas(info, avisarNuevas) {
          const antes = new Set(this.alertas.abiertas.map((a) => a.id));
          this.alertas = info;
          if (document.activeElement?.id !== "minutos-alerta") this.minutosAlerta = info.minutos;
          if (avisarNuevas) {
            for (const a of info.abiertas.filter((x) => !antes.has(x.id))) {
              this.avisar({
                texto: `${a.sensor_id} no da señal`, sub: a.mensaje, marca: "sin", ms: 10000,
                boton: "Ver", accion: () => this.seleccionar(a.sensor_id, true),
              });
            }
          }
          this.aplicarLente(false);
        },
        async guardarMinutos() {
          try {
            this.fijarAlertas(await api("PUT", "/admin/api/alertas/ajuste", { minutos: Number(this.minutosAlerta) }), false);
            this.avisar({ texto: "Alertas ajustadas", sub: `Avisan tras ${this.alertas.minutos} min sin señal.` });
          } catch (e) {
            this.avisarError(e);
          }
        },

        // ---------- Leads ----------
        get opcionesLead() {
          const c = this.cuentaLeads;
          return [{ valor: "todos", nombre: "Todos", cuenta: c.total },
            ...this.estadosLead.map((e) => ({ valor: e, nombre: ESTADOS_LEAD_PLURAL[e] || e, cuenta: c[e] || 0 }))];
        },
        get leadsFiltrados() {
          return this.filtroLead === "todos" ? this.leads : this.leads.filter((l) => l.estado === this.filtroLead);
        },
        async cargarLeads() {
          try {
            const lista = await api("GET", "/admin/api/leads");
            // Las notas que se están escribiendo (sin guardar todavía) no se pisan
            const locales = new Map(this.leads.filter((l) => notasLead.has(l.id)).map((l) => [l.id, l.notas]));
            this.leads = lista.map((l) => (locales.has(l.id) ? { ...l, notas: locales.get(l.id) } : l));
            this.leadsCargados = true;
          } catch (e) {
            this.avisarError(e);
          }
        },
        abrirNuevoLead() {
          this.nuevoLead = { ayuntamiento: "", nombre: "", cargo: "", email: "", telefono: "", plazas_estimadas: "", notas: "" };
          this.errorLead = "";
          this.despues(() => document.querySelector("#panel-leads .formulario input")?.focus());
        },
        async guardarLead() {
          if (!this.nuevoLead || this.guardando) return;
          const datos = { ...this.nuevoLead, plazas_estimadas: this.nuevoLead.plazas_estimadas ? Number(this.nuevoLead.plazas_estimadas) : null };
          this.guardando = true;
          this.errorLead = "";
          try {
            const lead = await api("POST", "/admin/api/leads", datos);
            this.leads = [lead, ...this.leads.filter((l) => l.id !== lead.id)];
            this.nuevoLead = null;
            this.avisar({ texto: `${lead.ayuntamiento}, añadido`, sub: "Estado: nuevo" });
          } catch (e) {
            this.errorLead = e.message;
          } finally {
            this.guardando = false;
          }
        },
        async cambiarEstadoLead(lead, estado) {
          const antes = lead.estado;
          lead.estado = estado;
          try {
            await api("PATCH", `/admin/api/leads/${lead.id}`, { estado });
          } catch (e) {
            lead.estado = antes;
            this.avisarError(e);
          }
        },
        programarNotas(lead) {
          clearTimeout(notasLead.get(lead.id));
          this.estadoNotas[lead.id] = "Sin guardar…";
          notasLead.set(lead.id, setTimeout(async () => {
            try {
              await api("PATCH", `/admin/api/leads/${lead.id}`, { notas: lead.notas });
              this.estadoNotas[lead.id] = "Guardado";
              setTimeout(() => { if (this.estadoNotas[lead.id] === "Guardado") this.estadoNotas[lead.id] = ""; }, 2500);
            } catch (e) {
              this.estadoNotas[lead.id] = `No se ha guardado: ${e.message}`;
            } finally {
              notasLead.delete(lead.id);
            }
          }, 900));
        },
        async borrarLead(lead) {
          try {
            await api("DELETE", `/admin/api/leads/${lead.id}`);
            this.leads = this.leads.filter((l) => l.id !== lead.id);
            this.confirmarBorrado = null;
            this.avisar({ texto: `${lead.ayuntamiento}, borrado` });
          } catch (e) {
            this.avisarError(e);
          }
        },

        // ---------- Avisos flotantes ----------
        avisar({ texto, sub = "", marca = "", boton = "", accion = null, ms = 5000 }) {
          const aviso = { n: ++numAviso, texto, sub, marca, boton, accion };
          this.avisos = [...this.avisos.slice(-2), aviso];   // como mucho tres a la vez
          this.programarCierre(aviso.n, ms);
        },
        avisarError(e) {
          this.avisar({ texto: "No se ha podido hacer", sub: e.message, ms: 8000 });
        },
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

        alEscape() {
          if (this.confirmarBorrado !== null) { this.confirmarBorrado = null; return; }
          if (this.confirmarReset && !this.reseteando) { this.confirmarReset = false; return; }
          if (this.confirmarBaja) { this.confirmarBaja = false; return; }
          if (this.editando) { this.cancelarEdicion(); return; }
          if (this.colocando || this.borrador) { this.cancelarAlta(); return; }
          if (this.seleccion) { this.deseleccionar(); return; }
          this.avisos.forEach((a) => this.quitarAviso(a.n));
        },
      };
    });
  });
})();
