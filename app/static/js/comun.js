/* Piezas comunes del mapa público y del panel de administración:
   utilidades, cifras que ruedan, marcadores y el plano de calles dibujado con Leaflet.
   Se carga antes que mapa.js / admin.js y antes que Alpine. */
window.Hueco = window.Hueco || {};

(function () {
  "use strict";

  // ---------- Utilidades ----------
  function metros(a, b) {
    // Distancia en línea recta (fórmula del haversine)
    const rad = Math.PI / 180;
    const dLat = (b.lat - a.lat) * rad;
    const dLng = (b.lng - a.lng) * rad;
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLng / 2) ** 2;
    return 2 * 6371000 * Math.asin(Math.sqrt(h));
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

  Hueco.util = { metros, escapar, partirCalle, slug, estadoVisual };

  // ---------- Dígitos que ruedan ----------
  // Cada cifra es una tira 0-9 que se desplaza; las celdas se emparejan desde la derecha.
  // Los separadores de un número ya formateado («1.234», «12,4») van en su propia celda, quietos.
  const CIFRA = /^[\d.,  ]*\d[\d.,  ]*$/;   // dígitos y separadores (también los espacios finos)
  const esDigito = (c) => c >= "0" && c <= "9";
  function celdaSigno(signo) {
    const celda = document.createElement("span");
    celda.className = "digitos__signo";
    celda.setAttribute("aria-hidden", "true");
    celda.textContent = signo;
    return celda;
  }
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
    const celdas = [...el.querySelectorAll(":scope > .digitos__celda, :scope > .digitos__signo")];
    if (!CIFRA.test(texto)) {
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
    const signos = [...texto];
    while (celdas.length > signos.length) celdas.shift().remove();
    while (celdas.length < signos.length) {
      const signo = signos[signos.length - celdas.length - 1];
      const nueva = esDigito(signo) ? celdaDigito(signo) : celdaSigno(signo);
      el.insertBefore(nueva, celdas[0] || null);
      celdas.unshift(nueva);
    }
    signos.forEach((signo, i) => {
      const celda = celdas[i];
      const digito = esDigito(signo);
      if (digito && celda.classList.contains("digitos__celda")) celda.firstChild.style.setProperty("--d", signo);
      else if (!digito && celda.classList.contains("digitos__signo")) celda.textContent = signo;
      else celda.replaceWith(digito ? celdaDigito(signo) : celdaSigno(signo));   // cambia de tipo: nace en su sitio
    });
  }

  // x-digitos="expresión": la cifra rueda dígito a dígito al cambiar
  document.addEventListener("alpine:init", () => {
    Alpine.directive("digitos", (el, { expression }, { evaluateLater, effect }) => {
      const leer = evaluateLater(expression);
      effect(() => leer((valor) => pintarDigitos(el, valor)));
    });
  });

  // ---------- Marcadores ----------
  // libre = el punto del logo (con halo); ocupada = la caja del icono; sin dato = caja hueca.
  // La plaza física lleva además un chip con su ID y el estado de la placa.
  let numMarcadores = 0;
  Hueco.htmlMarcador = function (fisica) {
    const retraso = ((numMarcadores++ * 0.618) % 1) * 3;   // halos desacompasados, no en bloque
    const chip = fisica ? '<span class="pm__chip"><i></i><span></span></span>' : "";
    return `<div class="pm" style="--retraso:${retraso.toFixed(2)}s"><span class="pm__halo"></span><span class="pm__forma"></span>${chip}</div>`;
  };

  // ---------- Plano de calles ----------
  // Lo dibujamos nosotros con las calles de OpenStreetMap: sin teselas de terceros (ni claves, ni
  // Internet el día de la presentación) y con los colores de la marca. Las calles tienen su anchura
  // real y se funden con el fondo lejos del barrio.
  const ANCHO_CALLE_M = { secondary: 22, tertiary: 15, residential: 11 };
  const COLOR_CALLE = { secondary: [37, 54, 81], tertiary: [32, 48, 73], residential: [27, 41, 63] };
  const COLOR_FONDO = [10, 20, 34];   // --fondo-hondo: las manzanas
  const NITIDO_M = 560;               // hasta aquí, el plano entero
  const FUNDIDO_M = 950;              // desde aquí, casi fundido con el fondo

  function metrosPorPixel(lat, zoom) {
    return (156543.03392 * Math.cos((lat * Math.PI) / 180)) / 2 ** zoom;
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

  /**
   * Dibuja el plano y los nombres de calle en un mapa de Leaflet.
   * - centro: punto desde el que se funden las calles lejanas (el Mercat de Russafa).
   * - callesConPlazas(): Set con las calles que tienen plazas (sus nombres van primero).
   * Devuelve las calles (GeoJSON) o null si no se han podido cargar: los puntos se siguen viendo.
   */
  Hueco.dibujarPlano = async function (mapa, { centro, callesConPlazas = () => new Set() }) {
    let calles;
    try {
      calles = await (await fetch("/api/calles")).json();
    } catch {
      return null;
    }
    if (!mapa.getPane("etiquetas")) {
      mapa.createPane("etiquetas");   // nombres de calle: encima de las calles, debajo de los puntos
      Object.assign(mapa.getPane("etiquetas").style, { zIndex: 450, pointerEvents: "none" });
    }
    const orden = { residential: 0, tertiary: 1, secondary: 2 };
    calles.features.sort((a, b) => (orden[a.properties.tipo] ?? 0) - (orden[b.properties.tipo] ?? 0));
    for (const f of calles.features) {
      const medio = puntoMedio(f.geometry.coordinates);
      f.properties.medio = medio;
      f.properties.color = colorCalle(f.properties.tipo, medio ? metros(centro, medio) : FUNDIDO_M);
    }
    const estilo = (f) => ({
      color: f.properties.color, opacity: 1, lineCap: "round", lineJoin: "round",
      weight: Math.max(1.5, (ANCHO_CALLE_M[f.properties.tipo] || ANCHO_CALLE_M.residential) / metrosPorPixel(centro.lat, mapa.getZoom())),
    });
    const capa = L.geoJSON(calles, {
      interactive: false, style: estilo,
      attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(mapa);
    mapa.setMaxBounds(capa.getBounds().pad(0.5));   // holgado: el panel o la hoja tapan parte del mapa

    // Nombres: nacen ocultos y solo se encienden los que caben en su calle sin pisar otro
    const etiquetas = [];
    for (const f of calles.features) {
      const medio = f.properties.medio;
      if (!medio || medio.longitud < 60 || metros(centro, medio) > NITIDO_M + 150) continue;
      const [prefijo, nombre] = partirCalle(f.properties.nombre);
      const texto = /^carrer/i.test(prefijo) ? nombre : f.properties.nombre;
      const marca = L.marker([medio.lat, medio.lng], {
        pane: "etiquetas", interactive: false, keyboard: false,
        icon: L.divIcon({
          className: `calle-etiqueta calle-etiqueta--${f.properties.tipo}`, iconSize: null,
          html: `<span class="oculta" style="transform: translate(-50%, -50%) rotate(${medio.angulo.toFixed(1)}deg)">${escapar(texto)}</span>`,
        }),
      }).addTo(mapa);
      marca.getElement()?.setAttribute("aria-hidden", "true");
      etiquetas.push({ marca, calle: f.properties.nombre, tipo: f.properties.tipo, longitud: medio.longitud });
    }

    // Un nombre por tramo, solo si cabe y no pisa otro (primero las calles grandes y las que tienen plazas)
    function colocarEtiquetas() {
      const zoom = mapa.getZoom();
      const mpp = metrosPorPixel(centro.lat, zoom);
      const conPlazas = callesConPlazas();
      const peso = (e) => ({ secondary: 3, tertiary: 2 }[e.tipo] || 1) + (conPlazas.has(e.calle) ? 1.5 : 0) + e.longitud / 1000;
      const puestas = [];
      const centros = new Map();   // calle → centros ya rotulados (el mismo nombre, bien separado)
      for (const e of [...etiquetas].sort((a, b) => peso(b) - peso(a))) {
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
    }

    colocarEtiquetas();
    mapa.on("zoomend", () => {
      capa.setStyle(estilo);   // las calles conservan su anchura real a cualquier zoom
      colocarEtiquetas();
    });
    return calles.features;
  };
})();
