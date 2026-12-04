/* Conexión en tiempo real con el servidor (WebSocket), con reconexión automática.
   El servidor manda {"tipo": "...", "datos": ...}: primero la foto completa y después cada cambio.
   Si el servidor cierra con 4401 (el panel sin sesión), no se reintenta: se llama a alNoAutorizado. */
window.Hueco = window.Hueco || {};

Hueco.conectar = function (ruta, { alMensaje, alEstado = () => {}, alNoAutorizado = null }) {
  let ws = null;
  let espera = 1000;
  let latido = null;
  let reintento = null;
  const url = () => `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}${ruta}`;

  function abrir() {
    clearTimeout(reintento);
    if (ws && ws.readyState <= 1) return;  // ya conectando o conectado
    ws = new WebSocket(url());
    ws.onopen = () => {
      espera = 1000;
      alEstado(true);
      latido = setInterval(() => { if (ws.readyState === 1) ws.send("ping"); }, 25000);
    };
    ws.onmessage = (evento) => {
      const { tipo, datos } = JSON.parse(evento.data);
      if (tipo !== "pong") alMensaje(tipo, datos);
    };
    ws.onclose = (evento) => {
      clearInterval(latido);
      alEstado(false);
      if (evento.code === 4401 && alNoAutorizado) {
        alNoAutorizado();
        return;
      }
      reintento = setTimeout(abrir, espera);
      espera = Math.min(espera * 2, 15000);
    };
  }

  // Al volver a la pestaña (p. ej. tras bloquear el móvil) se reconecta sin esperar
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && (!ws || ws.readyState === WebSocket.CLOSED)) {
      espera = 1000;
      abrir();
    }
  });
  abrir();
};
