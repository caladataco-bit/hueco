"""Páginas públicas."""
from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from ..plantillas import plantillas

router = APIRouter(include_in_schema=False)


@router.get("/", response_class=HTMLResponse)
def inicio(request: Request):
    # Página provisional de la fase 1: en la fase 5 se sustituye por la landing
    return plantillas.TemplateResponse(request, "provisional.html", {})
