# Personalización del Admin Django

Este proyecto centraliza la configuración del admin en el paquete `adminsite`.

## Estructura
| Archivo | Propósito |
|---------|-----------|
| `adminsite/actions.py` | Acciones reutilizables (activar/desactivar participantes, desactivar roles). |
| `adminsite/registry.py` | Registro de ModelAdmin, inlines y branding (site_header, etc.). |
| `core/admin.py` | Shim: `from adminsite.registry import *` para no romper autodiscovery. |
| `templates/admin/base_site.html` | Override visual: logo, título, estilos básicos. |

## Branding aplicado
En `adminsite/registry.py`:
```python
admin.site.site_header = "Administración COCOGUM Central"
admin.site.site_title = "COCOGUM Central"
admin.site.index_title = "Panel de Control"
```

Template override (`templates/admin/base_site.html`) carga logo desde:
```
static/images/logos/logococogum.webp
```
Asegúrate de que el archivo exista y se haya ejecutado `collectstatic` en despliegues productivos.

## Añadir nuevas acciones
1. Crear función en `adminsite/actions.py`:
```python
from django.contrib import messages
from django.db import transaction
from core.audit import audit_log

@admin.action(description="Mi acción")
def mi_accion(modeladmin, request, queryset):
    with transaction.atomic():
        # modificar queryset
        audit_log(actor=request.user, action='OTHER', target_model='Model', target_pk=None,
                  metadata={'info': 'detalle'})
    messages.success(request, "Acción ejecutada")
```
2. Agregar la acción en la clase `ModelAdmin` correspondiente dentro de `registry.py`:
```python
class AlgoAdmin(admin.ModelAdmin):
    actions = [mi_accion]
```

## Agregar un nuevo modelo al admin
```python
from django.contrib import admin
from core.models import MiModelo

@admin.register(MiModelo)
class MiModeloAdmin(admin.ModelAdmin):
    list_display = ("id", "campo", "creado_en")
    search_fields = ("campo",)
```
Colocar esto dentro de `adminsite/registry.py` (o dividir en submódulos si crece).

## Extender estilos
- Crear `static/admin/css/branding.css` y cargar en `{% block extrastyle %}` del template.
- Evitar modificar directamente archivos de Django.

## Consideraciones de auditoría
- Preferir acciones masivas con `transaction.atomic()`.
- Registrar siempre cambios significativos con `audit_log()` (acción, modelo, pk, metadata).

## Próximas mejoras sugeridas
- Añadir filtro por rangos de fecha usando `DateRangeFilter` (paquete externo si se aprueba).
- Leer-only admin para logs históricos (ya aplicado en `AuditLogAdmin`).
- Integrar un dashboard resumido en `index.html` extendiendo plantilla base de admin.

## Troubleshooting
| Problema | Causa común | Solución |
|----------|-------------|----------|
| Logo no aparece | Ruta errónea o falta en static | Verificar archivo y `collectstatic`. |
| Acción no se muestra | No incluida en `actions` de la clase | Agregarla a la lista `actions`. |
| Cambios de branding no aplican | Cache navegador | Hard refresh (Ctrl+F5). |

