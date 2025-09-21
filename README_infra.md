# Infraestructura Base (Traefik + Postgres + Redis + Django)

## Objetivo
Proveer una base reproducible para desarrollo y futura ampliación multi-portal usando Traefik como reverse proxy dinámico.

## Servicios
- traefik: Reverse proxy / entrypoint HTTP (80). Configuración dinámica via labels Docker.
- app_central: Django + Gunicorn sirviendo la API central.
- db_central: PostgreSQL 15 (persistencia volumen `postgres_data_central`).
- redis: Cache para catálogo geográfico y futuras optimizaciones (opcional en settings por variable REDIS_HOST).

## Puertos
- 80 (host) -> Traefik (rutea hacia app_central puerto interno 8000).

## Variables Clave
Ver `.env.example` y copiar a `.env`.
- SECRET_KEY
- DEBUG
- POSTGRES_* (host debe ser `db_central` dentro de la red interna)
- REDIS_HOST=redis (para activar cache)

## Comandos Básicos
Levantar stack:
```
docker compose up --build -d
```
Ver logs central:
```
docker compose logs -f app_central
```
Ejecutar migraciones manualmente (primera vez):
```
docker compose exec app_central python manage.py migrate
```
Cargar catálogo geográfico (versión real):
```
docker compose exec app_central python manage.py load_geo_catalogs --csv datos/municipioscolombia1.csv --version v1 --notes "Carga inicial" --regions-file datos/regionalescolombia.csv
```

## Añadir Nuevos Portales (Futuro)
Cada portal podrá:
1. Compartir imagen base y exponer un router Traefik adicional.
2. O desplegarse como servicio separado (app_portal_colombia) con labels:
```
labels:
  - "traefik.enable=true"
  - "traefik.http.routers.portal_colombia.rule=Host(`colombia.localhost`)">
  - "traefik.http.routers.portal_colombia.entrypoints=web"
  - "traefik.http.services.portal_colombia.loadbalancer.server.port=8000"
```
Ajustando `/etc/hosts` para desarrollo:
```
127.0.0.1 colombia.localhost
```

## Escalabilidad
- Añadir más instancias `app_central` basta con escalar el servicio: `docker compose up --scale app_central=3 -d`.
- Traefik balancea por round-robin automáticamente.
- Para HTTPS se añadirá config ACME (`--entrypoints.websecure.address=:443` + certificados Let's Encrypt).

## Notas
- Gunicorn reemplaza runserver para mayor realismo.
- El volumen de código se monta para hot reload parcial (migraciones y comandos).
- En producción se recomienda construir imagen inmutable sin montar `.`.
