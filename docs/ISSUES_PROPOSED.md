# Backlog Propuesto Inicial

## Seguridad
- Endpoint `/health/` JSON con información básica.
- Rotación dual de `SERVICE_JWT_SECRET` (clave primaria/secundaria).
- Permissions-Policy más granular (clipboard-read, fullscreen, etc. en deny).

## Observabilidad
- Métricas Prometheus (tiempo de respuesta, conteo requests).
- Integrar logs estructurados JSON.

## Autenticación / Autorización
- Reemplazar tokens internos por JWT en endpoints internos restantes.
- Añadir scopes/claims de servicio.

## Administración
- Filtros avanzados en admin para Auditoría.
- Export CSV de roles de gobernanza.

## Developer Experience
- Makefile / script unify tasks.
- Pre-commit hooks (format, bandit, pip-audit).

## Documentación
- Diagramas de arquitectura (plantUML / mermaid).
- Guía de contribución extendida (CONTRIBUTING.md).

## Performance
- Cache select_related/prefetch en endpoints governance.
- Revisión índices DB (participant email, governance role fields).

