# COCOGUM Central

![CI](https://github.com/cocogum/cocogum_central/actions/workflows/ci.yml/badge.svg)

Plataforma central (Django + DRF) para coordinar portales y servicios satélite (registro, Vavir, futuros portales regionales). Incluye base de despliegue con Docker, Traefik y Postgres.

## Características
- Django 5 + DRF
- Admin personalizado (branding propio)
- Tokens internos simples para endpoints compartidos
 - JWT service-to-service (endpoint `/api/internal/ping/`) para reemplazar tokens estáticos
- Preparado para Traefik (HTTPS / Let's Encrypt)
- Documentación interna en `ayudas/`

## Estructura mínima
```
central/          # settings/urls activos
core/             # vistas y lógica base
api/              # endpoints DRF
adminsite/        # registro y acciones admin
ayudas/           # documentación interna
services/registro # microservicio registro (admin0 stack)
```

## Requisitos
- Docker / Docker Compose
- (Opcional) Python local si quieres ejecutar comandos fuera de contenedor

## Primer uso (desarrollo local)
```bash
docker compose -f docker-compose.local.yml up --build -d
docker compose -f docker-compose.local.yml exec app python manage.py migrate
docker compose -f docker-compose.local.yml exec app python manage.py createsuperuser
```
Visita: http://localhost:8000/

## Despliegue producción (resumen)
1. Crear red proxy compartida (si no existe): `docker network create proxy`
2. Completar `.env` con dominios y secretos reales.
3. Levantar stack: `docker compose -f docker-compose.prod.yml up -d --build`
4. Verificar certificados HTTPS (Traefik + Let's Encrypt).

## Variables de entorno clave
- `DJANGO_SECRET_KEY` (obligatoria en prod)
- `INTERNAL_SHARED_TOKEN` (endpoints internos)
- `POSTGRES_*` (credenciales DB)
- `ACME_EMAIL` (Let's Encrypt)
- `DOMAIN` (para reglas Traefik prod)

Ejemplos en: `.env.example` y `.env.production.example`.

## Seguridad
Componentes implementados:
- Cabeceras endurecidas vía Traefik (`docker-compose.prod.yml`): HSTS, Referrer-Policy, Permissions-Policy, CSP restrictiva, X-Frame-Options (frameDeny), nosniff.
- Forzado HTTPS (`FORCE_HTTPS=True`) y cookies seguras + SameSite.
- Validación de `SECRET_KEY` en producción (error si insegura).
- Análisis estático Bandit y auditoría de dependencias (pip-audit) en CI.
- Plan de mitigación de alertas: `ayudas/plan_mitigacion_alertas.md`.
- Monitoreo básico / health scripts: `scripts/health_check.sh` y `ayudas/health_monitoring.md`.
- Guía de secretos: `ayudas/secrets.md`.
 - JWT service-to-service: `ayudas/jwt_service.md`.

Próximas mejoras (ver issues / roadmap): endpoint `/health/` JSON, métricas Prometheus, rotación automática de tokens.

## Flujo de contribución
1. Crear rama feature: `git checkout -b feature/nombre`
2. Commit atómico y descriptivo.
3. Pull Request / Merge.

## Próximos pasos
- Endpoint `/health/` con estado detallado
- Métricas y exporter Prometheus
- Sistema de autenticación de servicio más robusto (JWT / OAuth2)

## Licencia
Pendiente de definir.
