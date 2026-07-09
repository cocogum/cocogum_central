# Checklist Despliegue Limpio COCOGUM Central

## Preparación
- [ ] Repositorio limpio (`git status` sin cambios pendientes)
- [ ] `.env` completo (sin marcadores REEMPLAZAR_)
- [ ] Red docker compartida para Traefik: `docker network create proxy` (si no existe)
- [ ] Puertos 80/443 libres
- [ ] DNS apuntando a servidor (A/AAAA y CNAME si aplica)

## Variables Clave
- [ ] DJANGO_SECRET_KEY establecida
- [ ] INTERNAL_SHARED_TOKEN (64 hex)
- [ ] POSTGRES_PASSWORD fuerte
- [ ] DOMAIN / DJANGO_ALLOWED_HOSTS correctos
- [ ] ACME_EMAIL válido
- [ ] FORCE_HTTPS=True (en producción)
- [ ] ENABLE_HSTS=True (solo si dominio ya sirve HTTPS estable)

## Primer Arranque
```bash
docker compose -f docker-compose.prod.yml up -d --build
```
- [ ] Ver logs Traefik: `docker compose -f docker-compose.prod.yml logs -f traefik`
- [ ] Ver logs app: `docker compose -f docker-compose.prod.yml logs -f app`

## Migraciones y Superusuario
```bash
docker compose -f docker-compose.prod.yml exec app python manage.py migrate
docker compose -f docker-compose.prod.yml exec app python manage.py createsuperuser
```

## Verificaciones Manuales
- [ ] Acceso HTTPS al dominio principal (cert válido)
- [ ] Redirección HTTP -> HTTPS funciona
- [ ] /admin carga con branding
- [ ] `python manage.py check --deploy` sin errores críticos
- [ ] Cabeceras de seguridad presentes (curl -I)

## Post Arranque
- [ ] Backup volumen Postgres configurado (script o snapshot)
- [ ] Establecer monitoreo básico (uptime / healthcheck)
- [ ] Programar rotación de tokens cada X meses

## Mantenimiento
- [ ] Actualizar dependencias trimestralmente
- [ ] Revisar logs de acceso/errores semanalmente
- [ ] Auditar usuarios admin periódicamente

## Rollback Sencillo
1. `docker compose -f docker-compose.prod.yml logs > logs_snapshot.txt`
2. `docker compose -f docker-compose.prod.yml down`
3. Restaurar desde backup DB (si aplica)
4. `docker compose -f docker-compose.prod.yml up -d --build` con la versión anterior

## Próximas Mejoras
- Script automatizado para health + cabeceras
- Añadir Bandit / pip-audit al workflow CI
- Implementar Permissions-Policy en Traefik
