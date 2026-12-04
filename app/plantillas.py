"""Motor de plantillas HTML (Jinja2), compartido por todas las rutas."""
from __future__ import annotations

import re

from fastapi.templating import Jinja2Templates
from markupsafe import Markup, escape

from .config import RAIZ

plantillas = Jinja2Templates(directory=RAIZ / "app" / "templates")

# Lo que todavía falta (cifras con fuente, precio, fotos…) va en los textos como «[PENDIENTE: …]» o
# «[FOTO: …]». El filtro `pendientes` lo envuelve en <mark class="pendiente"> para que se vea a la legua.
PENDIENTE = re.compile(r"\[(?:PENDIENTE|FOTO): [^\]]+\]")


def marcar_pendientes(texto: object) -> Markup:
    seguro = str(escape(texto))   # primero se escapa todo; los corchetes y los «:» no cambian
    return Markup(PENDIENTE.sub(lambda m: f'<mark class="pendiente">{m.group(0)}</mark>', seguro))


plantillas.env.filters["pendientes"] = marcar_pendientes
