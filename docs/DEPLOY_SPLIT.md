## Despliegue Separado: Central vs Admin0

Estructura de carpetas en servidor `/home`:
```
/home/cocogum_central   (repo central)
/home/admin0            (copia parcial o submódulo para traefik + registro + vavir)
/home/portal_colombia   (futuro)
```

Se usa una red Docker externa compartida `cocogum_proxy` para que Traefik (admin0) enrute hacia `app_central` y futuros portales.

### 1. Crear red externa una sola vez
```
docker network create proxy
```

### 2. Despliegue Central
En `/home/cocogum_central`:
```
cp .env.production.example .env.production
# Editar SECRET_KEY, DB, tokens
docker compose -f docker-compose.central.yml build
docker compose -f docker-compose.central.yml up -d
```

### 3. Despliegue Admin0 (Traefik + Registro + Vavir placeholder)
Copiar `services/registro` y `docker-compose.admin0.yml` a `/home/admin0` junto con archivo `.env.admin0`:
```
PRIMARY_DOMAIN=cocogum.com.co
LETSENCRYPT_EMAIL=admin@cocogum.com.co
INTERNAL_SHARED_TOKEN=SECRETO_COMPARTIDO
REGISTRO_SHARED_TOKEN=SECRETO_REGISTRO
CENTRAL_INTERNAL_ENDPOINT=http://cocogum_central:8000/api/internal/participants/
```

Levantar:
```
docker compose -f docker-compose.admin0.yml build
docker compose -f docker-compose.admin0.yml up -d
```

### 4. DNS Requerido
- A/AAAA `cocogum.com.co` -> IP servidor
- CNAME/A `www.cocogum.com.co` -> IP
- `registro.cocogum.com.co` -> IP
- `vavir.cocogum.com.co` -> IP

### 5. Flujo tokens
- Misma cadena en `INTERNAL_SHARED_TOKEN` tanto en central como en admin0 (.env.production y .env.admin0).
- `REGISTRO_SHARED_TOKEN` solo vive en admin0 (consumido por clientes del registro).

### 6. Prueba rápida
1. curl https://cocogum.com.co/geo/version/
2. curl -H "X-Registro-Token: <REGISTRO_SHARED_TOKEN>" -d '{"email":"x@y.com","nombre":"Test"}' https://registro.cocogum.com.co/registrations/
3. Aprobar vía:
```
curl -X POST -H "X-Internal-Auth: <INTERNAL_SHARED_TOKEN>" https://registro.cocogum.com.co/registrations/<id>/review -d '{"approve": true}' -H 'Content-Type: application/json'
```
4. Revisar en central /admin/ que participant existe.

### 7. Monitoreo básico
```
docker compose -f docker-compose.central.yml logs -f app_central
docker compose -f docker-compose.admin0.yml logs -f traefik
```

### 8. Próximos pasos
- Reemplazar placeholder Vavir por servicio real.
- Añadir portal país con su propio contenedor y labels Traefik.
- Métricas / observabilidad (Prometheus + Traefik metrics).
