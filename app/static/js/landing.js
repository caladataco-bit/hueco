/* Landing para ayuntamientos: componente Alpine «landing».
   - Portada: la fila de plazas (la animación se puede repetir).
   - Russafa en directo: la cifra de libres llega por WebSocket, con su etiqueta de demo.
   - Índice: marca el apartado que se está leyendo.
   - «El problema»: Sin HUECO / Con HUECO sobre la foto (se enseña sola una vez).
   - «Cómo funciona»: «Aparca un coche» recorre sensor → servidor → móvil con el protocolo real.
   - «Solicita un piloto»: valida, envía en JSON y enseña el resultado sin recargar.
   Nada de esto decide si una plaza está libre: eso lo hace el Arduino; aquí solo se cuenta.
   Se carga antes que Alpine (y después de tiempo-real.js y comun.js). */
(function () {
  "use strict";

  const config = JSON.parse(document.getElementById("config-landing").textContent);
  const t = config.t;
  const reducido = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const esperar = (ms) => new Promise((listo) => setTimeout(listo, reducido() ? 0 : ms));
  const rellenar = (texto, datos) => texto.replace(/\{(\w+)\}/g, (marca, clave) => (clave in datos ? datos[clave] : marca));

  // Las mismas reglas que el servidor (leads.validar_solicitud): así los errores salen antes de enviar
  const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
  const TELEFONO = /^\+?[0-9 ().-]{6,40}$/;
  const ORDEN_CAMPOS = ["ayuntamiento", "nombre", "cargo", "email", "telefono", "plazas_estimadas", "mensaje", "acepto"];
  const FORMULARIO_VACIO = { ayuntamiento: "", nombre: "", cargo: "", email: "", telefono: "",
                             plazas_estimadas: "", mensaje: "", acepto: false, web: "" };

  // Diagrama: un coche a 18 cm (es un ejemplo, lo dice el pie). Las líneas son las del protocolo del
  // sketch: el servidor pregunta «2» (¿ocupada?) y «1» (distancia); 0 cm = sin eco.
  const LECTURA_CM = 18;
  const lineasConsola = (ocupada) => [
    ["→", "2"], ["←", `OCUPADA:${ocupada ? 1 : 0}`], ["→", "1"], ["←", `DIST_CM:${ocupada ? LECTURA_CM : 0}`],
  ];

  document.addEventListener("alpine:init", () => {
    Alpine.data("landing", () => ({
      t,
      // Russafa en directo
      conectado: false,
      libres: config.inicial.libres,
      total: config.inicial.total,
      placa: config.placa,
      // Índice
      actual: null,
      // La foto del problema
      vista: "sin",
      vistaTocada: false,
      // La cadena sensor → servidor → móvil
      fase: "",
      recorriendo: false,
      cocheAparcado: false,
      cochePos: "fuera",        // fuera (esperando a la izquierda) · dentro · sale (hacia la derecha)
      sensorOcupada: false,
      movilOcupada: false,
      libresMovil: 4,
      textoCadena: "",
      // Formulario
      f: { ...FORMULARIO_VACIO },
      errores: {},
      errorGeneral: "",
      enviando: false,
      enviado: config.piloto_ok,
      textoOk: "",

      init() {
        Hueco.conectar("/ws", {
          alMensaje: (tipo, datos) => this.recibir(tipo, datos),
          alEstado: (ok) => { this.conectado = ok; },
        });
        // Los $refs aún no existen dentro de init(): se esperan al siguiente tic
        this.$nextTick(() => {
          this.$refs.formulario.noValidate = true;   // con JS valida la página, con mensajes en su idioma
          this.vigilarIndice();
          this.alVer(this.$refs.foto, 0.55, () => this.mostrarConHueco());
          // La cadena arranca cuando se ve el sensor (en el móvil los pasos van uno debajo de otro)
          this.alVer(this.$refs.cadena.querySelector(".paso__escena"), 0.6, () => this.recorrer(true));
        });
      },

      // ---------- Russafa en directo ----------
      recibir(tipo, datos) {
        if (tipo === "snapshot") {
          this.fijarResumen(datos.resumen);
          this.placa = datos.placa;
        } else if (tipo === "resumen") {
          this.fijarResumen(datos);
        } else if (tipo === "placa") {
          this.placa = datos;
        }
      },
      fijarResumen(r) {
        this.libres = r.libres;
        this.total = r.total;
      },
      get textoLibres() { return this.libres === 1 ? t.libres_n[0] : t.libres_n[1]; },
      get textoTotal() { return rellenar(t.de_total, { total: this.total }); },
      get textoHonesto() {
        const plantilla = this.placa && this.placa.en_directo ? t.honesto_directo : t.honesto_virtual;
        return rellenar(plantilla, { sensor: config.sensor_fisico });
      },

      // ---------- Portada ----------
      repetirFila() {
        const fila = this.$refs.fila;
        fila.classList.remove("fila--anima");
        void fila.offsetWidth;   // obliga al navegador a recalcular: así la animación empieza de cero
        fila.classList.add("fila--anima");
      },

      // ---------- Índice y apartados ----------
      vigilarIndice() {
        const observador = new IntersectionObserver((entradas) => {
          entradas.forEach((e) => { if (e.isIntersecting) this.actual = e.target.id; });
        }, { rootMargin: "-30% 0px -65% 0px" });   // el apartado que cruza la franja de lectura
        document.querySelectorAll(".apartado").forEach((s) => observador.observe(s));
      },
      // x-show enseña los elementos en el siguiente fotograma: para enfocarlos hay que esperar a ese
      despues(funcion) {
        this.$nextTick(() => requestAnimationFrame(() => requestAnimationFrame(funcion)));
      },
      alVer(elemento, umbral, accion) {
        if (!elemento) return;
        const observador = new IntersectionObserver((entradas) => {
          if (entradas.some((e) => e.isIntersecting)) {
            observador.disconnect();
            accion();
          }
        }, { threshold: umbral });
        observador.observe(elemento);
      },

      // ---------- El problema: la foto ----------
      async mostrarConHueco() {
        if (reducido()) return;   // sin movimiento, el cambio lo hace quien lee
        await esperar(2400);
        if (!this.vistaTocada) this.vista = "con";
      },

      // ---------- Cómo funciona: sensor → servidor → móvil ----------
      alternarCoche() {
        if (!this.recorriendo) this.recorrer(!this.cocheAparcado);
      },

      async recorrer(aparcar) {
        if (this.recorriendo || aparcar === this.cocheAparcado) return;
        this.recorriendo = true;
        this.cocheAparcado = aparcar;
        this.textoCadena = "";

        // 1. El coche entra por la izquierda o se va por la derecha
        if (aparcar) {
          this.cochePos = "fuera";
          await new Promise(requestAnimationFrame);
          this.cochePos = "dentro";
        } else {
          this.cochePos = "sale";
        }
        await esperar(900);

        // 2. El sensor mide y decide (el LED de la carcasa cambia)
        this.fase = "mide";
        this.sensorOcupada = aparcar;
        await esperar(700);

        // 3. La señal llega al servidor, que pregunta con el protocolo del sketch
        this.fase = "al-servidor";
        await esperar(550);
        this.fase = "consola";
        this.pintarConsola(aparcar);
        await esperar(1300);

        // 4. El servidor lo reparte y el mapa del móvil cambia la plaza al momento
        this.fase = "al-movil";
        await esperar(550);
        this.fase = "movil";
        this.movilOcupada = aparcar;
        this.libresMovil = aparcar ? 3 : 4;
        await esperar(600);

        if (!aparcar) this.cochePos = "fuera";   // vuelve a esperar a la izquierda, sin verse
        this.fase = "";
        this.textoCadena = aparcar
          ? rellenar(t.estado_ocupada, { cm: LECTURA_CM, umbral: config.umbral_cm })
          : rellenar(t.estado_libre, { umbral: config.umbral_cm });
        this.recorriendo = false;
      },

      get lectura() { return this.sensorOcupada ? `${LECTURA_CM} cm` : t.sin_eco; },

      pintarConsola(ocupada) {
        const lineas = lineasConsola(ocupada).map(([direccion, texto], i) => {
          const p = document.createElement("p");
          p.className = "consola__linea consola__linea--nueva";
          p.style.setProperty("--i", i);
          const flecha = document.createElement("span");
          flecha.className = "consola__dir";
          flecha.textContent = direccion;
          p.append(flecha, texto);
          return p;
        });
        this.$refs.consola.replaceChildren(...lineas);
      },

      // ---------- Solicita un piloto ----------
      limpiarError(campo) {
        if (!this.errores[campo]) return;
        const quedan = { ...this.errores };
        delete quedan[campo];
        this.errores = quedan;
        if (!Object.keys(quedan).length) this.errorGeneral = "";
      },

      validar() {
        const f = this.f;
        const errores = {};
        for (const campo of ["ayuntamiento", "nombre", "email"]) {
          if (!String(f[campo]).trim()) errores[campo] = "requerido";
        }
        for (const campo of ["ayuntamiento", "nombre"]) {
          if (!errores[campo] && String(f[campo]).trim().length < 2) errores[campo] = "corto";
        }
        if (!errores.email && !EMAIL.test(f.email.trim())) errores.email = "email";
        if (f.telefono.trim() && !TELEFONO.test(f.telefono.trim())) errores.telefono = "telefono";
        const plazas = String(f.plazas_estimadas).replace(/[.,\s]/g, "");
        if (plazas && !(/^\d+$/.test(plazas) && +plazas >= 1 && +plazas <= 1e6)) errores.plazas_estimadas = "numero";
        if (!f.acepto) errores.acepto = "consentimiento";
        return errores;
      },

      enfocarPrimerError() {
        const campo = ORDEN_CAMPOS.find((c) => this.errores[c]);
        if (campo) this.$nextTick(() => this.$refs.formulario.querySelector(`[name="${campo}"]`)?.focus());
      },

      async enviar() {
        if (this.enviando) return;
        this.errores = this.validar();
        if (Object.keys(this.errores).length) {
          this.errorGeneral = t.error_revisa;
          this.enfocarPrimerError();
          return;
        }
        this.enviando = true;
        this.errorGeneral = "";
        try {
          const respuesta = await fetch("/piloto", {
            method: "POST",
            headers: { "Content-Type": "application/json", Accept: "application/json" },
            body: JSON.stringify({ ...this.f, idioma: config.lang }),
          });
          if (respuesta.status === 201) {
            this.textoOk = rellenar(t.ok_texto, { nombre: this.f.nombre.split(" ")[0], email: this.f.email });
            this.enviado = true;
            this.despues(() => this.$refs.ok.focus());
          } else if (respuesta.status === 422) {
            this.errores = (await respuesta.json()).errores || {};
            this.errorGeneral = t.error_revisa;
            this.enfocarPrimerError();
          } else if (respuesta.status === 429) {
            this.errorGeneral = t.error_espera;
          } else {
            this.errorGeneral = t.error_red;
          }
        } catch {
          this.errorGeneral = t.error_red;
        } finally {
          this.enviando = false;
        }
      },

      otraSolicitud() {
        // Se quedan los datos de contacto; lo de la zona y el permiso se piden otra vez
        const { ayuntamiento, nombre, cargo, email, telefono } = this.f;
        this.f = { ...FORMULARIO_VACIO, ayuntamiento, nombre, cargo, email, telefono };
        this.errores = {};
        this.errorGeneral = "";
        this.textoOk = "";
        this.enviado = false;
        if (location.search.includes("piloto=")) history.replaceState(null, "", `?lang=${config.lang}#piloto`);
        this.despues(() => this.$refs.formulario.querySelector('[name="plazas_estimadas"]')?.focus());
      },
    }));
  });
})();
