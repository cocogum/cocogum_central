# Configuración de Entorno

Se incluye `.env.example` con variables mínimas para ejecutar el proyecto usando PostgreSQL 17.x.

## Pasos Rápidos
1. Copiar `.env.example` a `.env`.
2. Generar SECRET_KEY segura:
```bash
python -c "import secrets;print(secrets.token_urlsafe(64))"
```
3. Ajustar credenciales Postgres existentes.
4. Crear base de datos si no existe:
```sql
CREATE DATABASE cocogum_central_db;
CREATE USER central_admin WITH PASSWORD '***';
GRANT ALL PRIVILEGES ON DATABASE cocogum_central_db TO central_admin;
```
5. Ejecutar migraciones:
```bash
python manage.py migrate
```
6. Crear superusuario:
```bash
python manage.py createsuperuser
```

## Variables Clave
- POSTGRES_DB: Nombre de la base.
- POSTGRES_USER / POSTGRES_PASSWORD: Credenciales.
- POSTGRES_HOST / POSTGRES_PORT: Host/puerto (localhost en desarrollo).
- VAVIR_API_URL: Endpoint del servicio Vavir.

## Notas
- No subir `.env` al repositorio.
- En despliegue usar `DJANGO_DEBUG=False` y restringir `DJANGO_ALLOWED_HOSTS`.
- Para múltiples entornos (dev/stage/prod) usar archivos `.env.*` o inyección por contenedor.
