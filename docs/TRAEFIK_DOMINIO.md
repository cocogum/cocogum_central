# Configuración de Dominio y Traefik (Arquitectura Split)

## Objetivo
Servir `cocogum.com.co` y subdominios (registro, vavir, etc.) usando Traefik en el stack `admin0`, mientras el stack `central` corre sin su propio proxy público y se conecta a la red externa `proxy`.

## Componentes
- Stack central (`docker-compose.central.yml`): servicio `app_central` con labels Traefik y unido a red externa `proxy`.
- Stack admin0 (`docker-compose.admin0.yml`): Traefik + servicios satélite (registro, vavir placeholder).
- Red Docker externa: `proxy` (crear antes si no existe).

## Pasos Infraestructura
1. Crear red externa (si no existe):
   ```bash
   docker network create proxy
   ```
2. Desplegar stack central (mismo host):
   ```bash
   docker compose -f docker-compose.central.yml --env-file .env.production up -d --build
   ```
3. Desplegar stack admin0:
   ```bash
   docker compose -f docker-compose.admin0.yml --env-file .env.admin0 up -d --build
   ```
4. Verificar contenedores:
   ```bash
   docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Networks}}'
   ```

## Variables Clave
En `.env.production` y `.env.admin0` defina:
```
PRIMARY_DOMAIN=cocogum.com.co
LETSENCRYPT_EMAIL=admin@cocogum.com.co
INTERNAL_SHARED_TOKEN=<token_sincronizado>
```

## DNS Requerido
| Registro | Tipo | Valor | Propósito |
|----------|------|-------|-----------|
| @        | A    | IP pública servidor | raíz dominio (central) |
| www      | A    | IP pública servidor | www -> central |
| registro | A    | IP pública servidor | microservicio registro |
| vavir    | A    | IP pública servidor | placeholder vavir |

(Alternativa: usar CNAME apuntando a un registro `@` si infraestructura DNS lo permite.)

## Certificados TLS
Traefik está configurado con HTTP-01 ACME (`web` -> `websecure`). Asegúrese de exponer puertos 80 y 443 sin bloqueo firewall y sin otro servidor escuchando.

## Flujo de Resolución
1. Cliente solicita https://cocogum.com.co
2. DNS -> IP servidor.
3. Traefik (admin0) recibe petición y evalúa reglas docker: router `central` (labels en app_central). Redirige a puerto interno 8000.
4. Para https://registro.cocogum.com.co aplica router `registro` -> contenedor FastAPI.

## Troubleshooting
| Síntoma | Causa probable | Solución |
|---------|----------------|----------|
| 404 Traefik (page not found) | Servicio sin label o red `proxy` faltante | Revisar labels y que ambos stacks usen `proxy` |
| Certificado no emite | Bloqueo puerto 80 / DNS no propagado | Abrir puertos, esperar propagación, revisar logs traefik | 
| 502 Bad Gateway | Contenedor `app_central` unhealthy o caído | `docker logs cocogum_central`, revisar migrations/log |

## Logs Útiles
```bash
docker logs -f traefik_admin0 | grep -i central
```

## Próximos Pasos
- Middleware de redirección HTTP->HTTPS (ya implícito con entrypoints, opcional agregar). 
- Rate limiting y compresión en Traefik.
- Separar Traefik de admin0 si se vuelve un gateway dedicado.
