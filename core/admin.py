"""Shim de compatibilidad.

Este módulo se mantiene para que Django lo autodetecte como `<app>.admin`,
pero toda la lógica real de administración vive ahora en `adminsite.registry`.
De esta forma centralizamos acciones, clases ModelAdmin e inlines en un
único lugar y mantenemos este archivo mínimo para no romper convenciones.
"""

from adminsite.registry import *  # noqa: F401,F403

# Nota: cualquier extensión futura del admin debe hacerse en
# `adminsite/registry.py` o dividirse en submódulos dentro de `adminsite/`.
