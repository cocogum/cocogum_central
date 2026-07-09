# Monitoreo y Health Checks

Este documento describe cómo verificar rápidamente que COCOGUM Central está sano tras un despliegue.

## Scripts

### Bash
```bash
scripts/health_check.sh
APP_URL=https://cocogum.com.co scripts/health_check.sh
```

### PowerShell
```powershell
./scripts/health_check.ps1 -AppUrl https://cocogum.com.co
```

Checks ejecutados:
- `/` (landing)
- `/admin/login/` (admin operativo)

Código de salida != 0 indica fallo.

## Integración CI / Cron
- Puede añadirse un job en GitHub Actions con `curl` periódico (Scheduled). 
- Alternativa: usar un servicio externo de uptime.

## Cabeceras de Seguridad (Traefik)
Consolidación en `docker-compose.prod.yml`:
- HSTS (63072000s, includeSubdomains)
- X-Content-Type-Options: nosniff
- X-Frame-Options: DENY (via frameDeny)
- Referrer-Policy: strict-origin-when-cross-origin
- Permissions-Policy: geolocation=(), camera=(), microphone=()
- Content-Security-Policy: baseline restrictiva

Ajustar CSP al añadir recursos externos (por ejemplo CDNs: añadir `img-src https://cdn.example` o `script-src 'self' https://cdn.example`).

## Próximas mejoras
- Endpoint `/health/` dedicado retornando JSON (status DB, versión git, tiempo de arranque).
- Métricas Prometheus.
- Alerta automatizada (Slack / Email) ante fallos consecutivos.
