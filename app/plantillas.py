"""Motor de plantillas HTML (Jinja2), compartido por todas las rutas."""
from __future__ import annotations

from fastapi.templating import Jinja2Templates

from .config import RAIZ

plantillas = Jinja2Templates(directory=RAIZ / "app" / "templates")
