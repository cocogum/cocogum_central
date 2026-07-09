# Home / Landing

La página principal (`/`) sirve como presentación ejecutiva de COCOGUM Central.

## Ubicación de la vista
- Archivo: `core/views.py`
- Clase: `HomeView(TemplateView)`
- Template: `templates/home.html`
- Ruta: definida en `urls.py` con `path('', HomeView.as_view(), name='home')`

## Contexto que se inyecta
| Clave | Descripción |
|-------|-------------|
| `project_name` | Nombre configurable (default "COCOGUM Central"). |
| `generated_at` | Marca de tiempo del render. |
| `geo_version_endpoint` | URL relativa para mostrar versión del catálogo geográfico. |
| `repo_url` | (Opcional) URL del repositorio, si `settings.REPO_URL` está definido. |
| `objectives` | Lista de objetivos estratégicos mostrados como tarjetas. |
| `future_portals` | Listado de portales país planeados. |

## Personalización rápida
1. Cambiar objetivos: editar lista `objectives` en `HomeView.get_context_data`.
2. Ajustar portales: modificar `future_portals`.
3. Cambiar estilos: editar CSS inline en `templates/home.html` (se puede externalizar a un archivo static si crece).
4. Añadir datos dinámicos (ej. conteo de participantes): extender `get_context_data` e inyectar nuevos campos.

## Buenas prácticas
- Mantener lógica de consulta ligera (no cargar datasets grandes en el Home).
- Cachear futuros endpoints pesados antes de usarlos aquí.
- Evitar dependencias no necesarias para el render inicial.

## Próximas mejoras sugeridas
- Mostrar versión del backend y hash de commit.
- Añadir sección de estado (health check) cuando exista endpoint `/health`.
- Integrar métricas resumidas (participantes activos, roles asignados, etc.)
