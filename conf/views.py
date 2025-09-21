from django.shortcuts import render
from django.utils import timezone
import os

PROJECT_OBJECTIVES = [
    "Centralizar catálogo geográfico y versionado único.",
    "Facilitar portales país reutilizando un núcleo común.",
    "Establecer identidad y registro progresivo de participantes.",
    "Optimizar medios (imágenes) con normalización y ahorro de espacio.",
]

FUTURE_PORTALS = [
    {"name": "Portal Colombia (demo)", "url": "#", "status": "pendiente"},
]

def home(request):
    context = {
        "generated_at": timezone.now(),
        "project_name": "COCOGUM Central",
        "objectives": PROJECT_OBJECTIVES,
        "future_portals": FUTURE_PORTALS,
        "geo_version_endpoint": "/geo/version/",
        "repo_url": os.getenv("PROJECT_REPO_URL"),
    }
    return render(request, "home.html", context)
