/* Modo pitch (proyector): componente Alpine «pitch».
   - El plano de Russafa con las plazas en directo: el mismo WebSocket (/ws) que el mapa público.
   - El tablero: plazas libres (en vivo; simuladas salvo HUE-000, y se dice) y los minutos y el CO₂
     estimados. Salen de los aparcamientos de la demo y de los supuestos de app/kpis.py: si falta un
     supuesto, no hay cifra, hay [PENDIENTE: …].
   - La plaza física: cuando cambia, su ficha sale en grande al momento y el plano vuela hasta ella.
     Se recoge sola a los 8 s sin cambios (o se queda fija con R).
   Nada de esto decide si una plaza está libre: lo dice el Arduino (o el simulador); aquí se cuenta.
   Se carga antes que Alpine (y después de Leaflet, tiempo-real.js y comun.js). */
(function () {
  "use strict";

  const config = JSON.parse(document.getElementById("config-pitch").textContent);
  const t = config.t;
  const { estadoVisual } = Hueco.util;
  const reducido = window.matchMedia("(prefers-reduced-motion: reduce)");
  const rellenar = (texto, datos) => texto.replace(/\{(\w+)\}/g, (marca, clave) => (clave in datos ? datos[clave] : marca));
  const reglasPlural = new Intl.PluralRules(config.lang);
  const plural = (n, [uno, varios]) => (reglasPlural.select(n) === "one" ? uno : varios);
  const entero = new Intl.NumberFormat(config.lang, { maximumFractionDigits: 0 });
  const unDecimal = new Intl.NumberFormat(config.lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const supuesto = new Intl.NumberFormat(config.lang, { maximumFractionDigits: 2 });
  const reloj = new Intl.DateTimeFormat(config.lang, { hour: "2-digit", minute: "2-digit" });
  const UNIDADES = { minutos_vuelta: "min", km_vuelta: "km", g_co2_km: "g/km" };

  const FOCO_MS = 8000;        // la ficha grande se recoge sola tras 8 s sin cambios
  const VUELO_S = 1.1;
  const ZOOM_FOCO = 19;
  const SITIO_PLAZA = 0.28;    // con la ficha abierta, la plaza queda al 28 % del ancho del plano
  const DOCK_MS = 3000;        // los controles se esconden (y el cursor) tras 3 s sin mover el ratón
  const SINCRONIZAR_MS = 60000;
  const DOCE_HORAS_MS = 12 * 3600 * 1000;
  const CLAVE_DESDE = "hueco_pitch_desde";
  const CLAVE_ZOOM = "hueco_pitch_zoom";

  // Leaflet vive fuera de Alpine: sus objetos no se llevan bien con los proxies reactivos
  let mapa = null;
  const marcadores = new Map();
  let temporizadorFoco = null;
  let temporizadorDock = null;
  let numAviso = 0;

  // La cuenta empieza al abrir el modo pitch y aguanta una recarga; la de ayer no vale para hoy
  function desdeGuardado() {
    const guardado = localStorage.getItem(CLAVE_DESDE);
    const fecha = guardado ? new Date(guardado) : null;
    if (fecha && !Number.isNaN(fecha.getTime()) && Date.now() - fecha.getTime() < DOCE_HORAS_MS) return fecha;
    const ahora = new Date();
    localStorage.setItem(CLAVE_DESDE, ahora.toISOString());
    return ahora;
  }

  document.addEventListener("alpine:init", () => {
    Alpine.data("pitch", () => ({
      t,
      conectado: false,
      cargado: false,
      plazas: {},
      placa: config.placa,
      // Cuenta de la demo
      desde: desdeGuardado(),
      vueltas: 0,
      // Lo que maneja quien presenta
      formulas: false,
      zoomAuto: localStorage.getItem(CLAVE_ZOOM) !== "no",
      focoFijo: false,
      focoAbierto: false,
      qrGrande: false,
      ayuda: false,
      pantallaCompleta: false,
      dockVisible: true,
      dockEnfocado: false,
      avisos: [],
      anuncio: "",
      volverFoco: null,

      init() {
        Hueco.conectar("/ws", {
          alMensaje: (tipo, datos) => this.alMensaje(tipo, datos),
          alEstado: (ok) => { this.conectado = ok; },
        });
        // Los $refs aún no existen dentro de init(): se esperan al siguiente tic
        this.$nextTick(() => this.crearMapa());
        this.sincronizarCuenta();
        setInterval(() => this.sincronizarCuenta(), SINCRONIZAR_MS);
        document.addEventListener("fullscreenchange", () => { this.pantallaCompleta = !!document.fullscreenElement; });
        let espera = null;
        window.addEventListener("resize", () => {
          clearTimeout(espera);
          espera = setTimeout(() => {
            mapa?.invalidateSize();
            if (this.focoAbierto) this.volarA(this.fisica, false);
            else this.encuadrar(false);
          }, 200);
        });
        this.despertarDock();
      },

      // ---------- Datos derivados ----------
      get activas() { return Object.values(this.plazas).filter((p) => p.estado === "activo"); },
      get libres() { return this.cargado ? this.activas.filter((p) => p.ocupada === false).length : config.inicial.libres; },
      get total() { return this.cargado ? this.activas.length : config.inicial.total; },
      get textoTotal() { return rellenar(t.de_total, { total: this.total }); },
      get notaLibres() {
        if (!this.cargado) return "";
        const simuladas = this.activas.filter((p) => p.tipo !== "fisico").length;
        return rellenar(t.nota_libres, { simuladas, sensor: config.sensor_fisico });
      },
      get fisica() { return this.plazas[config.sensor_fisico] || null; },
      get estadoFisica() { return estadoVisual(this.fisica); },
      get textoEstadoFisica() { return { libre: t.libre, ocupada: t.ocupada, sin: t.sin_dato }[this.estadoFisica]; },
      get cmTexto() {
        const d = this.fisica?.distancia_cm;
        if (d == null) return "—";
        return d === 0 ? t.sin_eco : `${d} cm`;
      },
      get anchoMedida() {
        const d = this.fisica?.distancia_cm;
        return d ? (Math.min(d, config.escala_cm) / config.escala_cm) * 100 : 0;
      },
      // Lo que ha contestado la placa a «2» (la web no lo recalcula a partir de la distancia)
      get lineaProtocolo() {
        const ocupada = this.fisica?.ocupada;
        return ocupada == null ? "—" : `OCUPADA:${ocupada ? 1 : 0}`;
      },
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
      get claseEstadoPlaca() {
        return { directo: "estado-placa--directo", virtual: "estado-placa--virtual" }[this.estadoPlaca] || "";
      },
      // Lo simulado se dice: la plaza física solo cuenta como real con la placa en directo
      get textoHonesto() {
        return rellenar(this.estadoPlaca === "directo" ? t.honesto_directo : t.honesto_virtual, { sensor: config.sensor_fisico });
      },

      // KPIs estimados: las mismas fórmulas que app/kpis.py
      get minutos() {
        const m = config.supuestos.minutos_vuelta.valor;
        return m == null ? null : this.vueltas * m;
      },
      get co2Kg() {
        const { km_vuelta: km, g_co2_km: g } = config.supuestos;
        return km.valor == null || g.valor == null ? null : (this.vueltas * km.valor * g.valor) / 1000;
      },
      get textoMinutos() { return this.minutos == null ? "—" : entero.format(Math.round(this.minutos)); },
      get textoCo2() {
        const kg = this.co2Kg;
        if (kg == null) return "—";
        return kg < 100 ? unDecimal.format(kg) : entero.format(Math.round(kg));
      },
      get textoContando() { return rellenar(t.contando, { hora: reloj.format(this.desde) }); },
      get textoAparcamientos() { return plural(this.vueltas, t.aparcamientos_n); },
      fmtEntero(n) { return entero.format(n); },
      fmtSupuesto(clave) { return `${supuesto.format(config.supuestos[clave].valor)} ${UNIDADES[clave]}`; },

      get claseCuerpo() {
        const quieto = !this.dockVisible && !this.dockEnfocado && !this.qrGrande && !this.ayuda;
        return [this.formulas ? "pitch--formulas" : "", quieto ? "pitch--quieto" : ""].join(" ").trim();
      },

      // ---------- Plano ----------
      crearMapa() {
        const { centro, zoom } = config.barrio;
        mapa = L.map(this.$refs.lienzo, {
          center: [centro.lat, centro.lng], zoom, minZoom: 14, maxZoom: 20,
          zoomControl: false, attributionControl: false, zoomSnap: 0.25, keyboard: false,
        });
        L.control.attribution({ position: "bottomright", prefix: false }).addTo(mapa);
        mapa.on("moveend", () => this.pintarMarcador(this.fisica));
        Hueco.dibujarPlano(mapa, {
          centro: config.barrio.punto_partida,
          callesConPlazas: () => new Set(Object.values(this.plazas).map((p) => p.calle)),
        });
        if (this.cargado) {   // la foto del servidor llegó antes que el plano
          this.sincronizarMarcadores();
          this.encuadrar(false);
        }
      },

      encuadrar(animar = true) {
        const puntos = Object.values(this.plazas);
        if (!mapa || !puntos.length) return;
        const limites = L.latLngBounds(puntos.map((p) => [p.lat, p.lng]));
        const opciones = { padding: [72, 72], maxZoom: 17.25 };
        if (animar && !reducido.matches) mapa.flyToBounds(limites, { ...opciones, duration: VUELO_S });
        else mapa.fitBounds(limites, { ...opciones, animate: false });
      },

      // Con la ficha abierta, la plaza queda a la izquierda del plano y la ficha a la derecha
      volarA(p, animar = true) {
        if (!mapa || !p) return;
        const ancho = mapa.getSize().x;
        const punto = mapa.project([p.lat, p.lng], ZOOM_FOCO).add([ancho * (0.5 - SITIO_PLAZA), 0]);
        const centro = mapa.unproject(punto, ZOOM_FOCO);
        if (animar && !reducido.matches) mapa.flyTo(centro, ZOOM_FOCO, { duration: VUELO_S, easeLinearity: 0.2 });
        else mapa.setView(centro, ZOOM_FOCO, { animate: false });
      },

      crearMarcador(p) {
        const marca = L.marker([p.lat, p.lng], {
          icon: L.divIcon({ className: "pm-envoltorio", iconSize: [28, 28], html: Hueco.htmlMarcador(p.tipo === "fisico") }),
          keyboard: false, interactive: false,
        }).addTo(mapa);
        // El tablero y la ficha cuentan lo mismo en texto: los puntos se ocultan a los lectores de pantalla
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
        const fisica = p.tipo === "fisico";
        const clases = ["pm", "pm--" + estadoVisual(p)];
        if (fisica) clases.push("pm--fisica");
        if (this.focoAbierto && !fisica) clases.push("pm--apagada");   // la lente: solo la plaza real
        if (p._recien) clases.push("pm--recien");
        el.className = clases.join(" ");
        if (fisica) {
          marca.setZIndexOffset(500);
          const chip = el.querySelector(".pm__chip");
          chip.lastElementChild.textContent = `${p.id} · ${this.textoPlaca.split(" · ")[0]}`;
          // A la izquierda del punto si cabe; si no, a la derecha
          const x = mapa.latLngToContainerPoint([p.lat, p.lng]).x;
          const derecha = x < chip.offsetWidth + 34;
          chip.className = "pm__chip" + (derecha ? " pm__chip--derecha" : "")
            + ({ directo: " pm__chip--directo", virtual: " pm__chip--virtual" }[this.estadoPlaca] || "");
        }
      },

      pintarTodos() {
        for (const p of Object.values(this.plazas)) this.pintarMarcador(p);
      },

      // ---------- Mensajes del servidor ----------
      alMensaje(tipo, datos) {
        if (tipo === "snapshot") {
          this.plazas = Object.fromEntries(datos.plazas.map((p) => [p.id, p]));
          this.placa = datos.placa;
          this.sincronizarMarcadores();
          if (!this.cargado) {
            this.cargado = true;
            this.encuadrar(false);
          }
          this.sincronizarCuenta();   // al reconectar o tras un «reset demo»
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
          return;
        }
        this.plazas[p.id] = p;
        if (!marcadores.has(p.id)) { if (mapa) this.crearMarcador(p); }
        else if (!antes || antes.lat !== p.lat || antes.lng !== p.lng) marcadores.get(p.id).setLatLng([p.lat, p.lng]);
        // Un aparcamiento: la plaza pasa a ocupada (igual que cuenta el servidor en app/kpis.py)
        if (p.estado === "activo" && antes?.ocupada !== true && p.ocupada === true) this.vueltas++;
        if (antes?.ocupada === true && p.ocupada === false) this.brotar(p);
        if (p.id === config.sensor_fisico && estadoVisual(antes) !== estadoVisual(p)) this.alCambiarFisica(p);
        this.pintarMarcador(p);
      },

      brotar(p) {
        p._recien = true;
        setTimeout(() => {
          const actual = this.plazas[p.id];
          if (actual) { delete actual._recien; this.pintarMarcador(actual); }
        }, 4500);
      },

      // ---------- La plaza real en grande ----------
      alCambiarFisica(p) {
        const estado = { libre: t.libre, ocupada: t.ocupada, sin: t.sin_dato }[estadoVisual(p)].toLowerCase();
        const cm = p.distancia_cm;
        this.anuncio = rellenar(cm ? t.anuncio_cm : t.anuncio, { sensor: config.sensor_fisico, estado, cm });
        if (this.zoomAuto || this.focoFijo) this.abrirFoco();
      },

      abrirFoco() {
        if (!this.fisica) return;
        const yaAbierto = this.focoAbierto;
        this.focoAbierto = true;
        this.pintarTodos();
        if (!yaAbierto) this.volarA(this.fisica);
        this.programarCierre();
      },

      programarCierre() {
        clearTimeout(temporizadorFoco);
        if (!this.focoFijo) temporizadorFoco = setTimeout(() => this.cerrarFoco(), FOCO_MS);
      },

      cerrarFoco() {
        clearTimeout(temporizadorFoco);
        if (!this.focoAbierto || this.focoFijo) return;
        this.focoAbierto = false;
        this.pintarTodos();
        this.encuadrar(true);
      },

      // ---------- Controles ----------
      alternarFoco() {
        this.focoFijo = !this.focoFijo;
        if (this.focoFijo) {
          this.abrirFoco();
          this.avisar(rellenar(t.aviso_foco_si, { sensor: config.sensor_fisico }));
        } else {
          this.cerrarFoco();
          this.avisar(t.aviso_foco_no);
        }
      },

      alternarZoom() {
        this.zoomAuto = !this.zoomAuto;
        localStorage.setItem(CLAVE_ZOOM, this.zoomAuto ? "si" : "no");
        this.avisar(this.zoomAuto ? t.aviso_zoom_si : t.aviso_zoom_no);
      },

      alternarFormulas() { this.formulas = !this.formulas; },

      alternarPantalla() {
        if (document.fullscreenElement) document.exitFullscreen?.();
        else document.documentElement.requestFullscreen?.().catch(() => {});
      },

      reiniciarCuenta() {
        this.desde = new Date();
        localStorage.setItem(CLAVE_DESDE, this.desde.toISOString());
        this.vueltas = 0;
        this.avisar(t.aviso_cuenta);
      },

      async sincronizarCuenta() {
        try {
          const r = await fetch(`/admin/api/pitch?desde=${encodeURIComponent(this.desde.toISOString())}`,
            { headers: { Accept: "application/json" } });
          if (r.status === 401) { location.href = "/admin/entrar"; return; }
          if (r.ok) this.vueltas = (await r.json()).aparcamientos;
        } catch {
          // Sin conexión: se sigue contando con lo que llega por el WebSocket
        }
      },

      // Ensayo sin la placa: le da la vuelta a HUE-000. Si está ocupada, la placa virtual pasa a «medir»
      // 200 cm (destapada); si no, 12 cm (tapada). Con el Arduino de verdad no hace nada: el servidor
      // contesta 409 y se recuerda que hay que poner la mano.
      async alternarMano() {
        if (this.estadoPlaca !== "virtual") { this.avisar(t.mano_real); return; }
        const tapar = this.fisica?.ocupada !== true;
        const cm = tapar ? 12 : 200;
        try {
          const r = await fetch("/admin/api/placa/virtual", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ distancia_cm: cm }),
          });
          if (r.status === 401) { location.href = "/admin/entrar"; return; }
          if (r.status === 409) { this.avisar(t.mano_real); return; }
          if (!r.ok) return;
          this.avisar(tapar ? rellenar(t.mano_tapada, { cm }) : t.mano_fuera);
        } catch {
          // sin conexión con el servidor: el aviso de «Reconectando…» ya lo dice
        }
      },

      avisar(texto) {
        const aviso = { n: ++numAviso, texto };
        this.avisos = [...this.avisos.slice(-1), aviso];
        setTimeout(() => { this.avisos = this.avisos.filter((a) => a.n !== aviso.n); }, 2600);
      },

      // Diálogos (QR grande y atajos): el foco entra en el diálogo y vuelve a donde estaba al cerrar
      abrir(nombre) {
        if (this[nombre]) return;
        this.volverFoco = document.activeElement;
        this[nombre] = true;
        this.despues(() => this.$refs[nombre]?.querySelector("button")?.focus());
      },
      cerrar(nombre) {
        if (!this[nombre]) return;
        this[nombre] = false;
        this.volverFoco?.focus?.({ preventScroll: true });
        this.volverFoco = null;
      },
      get dialogo() { return this.ayuda ? "ayuda" : this.qrGrande ? "qrGrande" : null; },

      // x-show enseña los elementos en el siguiente fotograma: para enfocarlos hay que esperar a ese
      despues(funcion) {
        this.$nextTick(() => requestAnimationFrame(() => requestAnimationFrame(funcion)));
      },

      despertarDock() {
        this.dockVisible = true;
        clearTimeout(temporizadorDock);
        temporizadorDock = setTimeout(() => { this.dockVisible = false; }, DOCK_MS);
      },

      // ---------- Teclado: quien presenta lo maneja todo sin ratón ----------
      tecla(e) {
        if (e.ctrlKey || e.metaKey || e.altKey || e.repeat) return;
        if (e.target.closest?.("input, textarea, select, [contenteditable]")) return;
        const dialogo = this.dialogo;
        if (e.key === "Tab" && dialogo) {   // dentro de un diálogo, el foco no se escapa
          e.preventDefault();
          this.$refs[dialogo]?.querySelector("button")?.focus();
          return;
        }
        if (e.key === "Escape") {
          if (dialogo) this.cerrar(dialogo);
          else if (this.focoFijo) this.alternarFoco();
          else if (this.focoAbierto) this.cerrarFoco();
          else if (this.formulas) this.formulas = false;
          return;
        }
        const acciones = {
          f: () => this.alternarFormulas(),
          q: () => (this.qrGrande ? this.cerrar("qrGrande") : this.abrir("qrGrande")),
          z: () => this.alternarZoom(),
          r: () => this.alternarFoco(),
          0: () => this.reiniciarCuenta(),
          p: () => this.alternarPantalla(),
          l: () => { location.href = `?lang=${config.lang === "es" ? "en" : "es"}`; },
          m: () => this.alternarMano(),
          "?": () => (this.ayuda ? this.cerrar("ayuda") : this.abrir("ayuda")),
        };
        acciones["/"] = acciones["?"];   // según el teclado, «?» llega como «/» con mayúsculas
        const clave = e.key.toLowerCase();
        const accion = acciones[clave];
        if (!accion) return;
        // Con un diálogo abierto solo vale su propia tecla (que lo cierra) y Escape
        if (dialogo && !(dialogo === "qrGrande" ? clave === "q" : clave === "?" || clave === "/")) return;
        e.preventDefault();
        accion();
      },
    }));
  });
})();
