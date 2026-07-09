# Guía de gestión de secretos

Este documento resume cómo generar, rotar y proteger las variables sensibles del proyecto.

## Variables sensibles principales

| Variable | Uso | Generación recomendada |
|----------|-----|------------------------|
| `DJANGO_SECRET_KEY` | Firmar sesiones y tokens de Django | `python -c "import secrets;print(secrets.token_urlsafe(64))"` |
| `INTERNAL_SHARED_TOKEN` | Autenticación simple de endpoints internos | `python -c "import secrets;print(secrets.token_hex(32))"` (64 hex) |
| `REGISTRO_SHARED_TOKEN` | Token compartido para el servicio registro | Igual que INTERNAL_SHARED_TOKEN |
| `POSTGRES_PASSWORD` | Password DB Postgres | 24+ chars, mezcla mayúsculas, minúsculas, dígitos y símbolos |
| `SERVICE_JWT_SECRET` | Firmar JWT service-to-service | `python -c "import secrets;print(secrets.token_urlsafe(48))"` |

## Buenas prácticas

1. Nunca commitear archivos `.env` reales: ya están ignorados por `.gitignore`.
2. Mantener los archivos `*.example` como referencia mínima y sin valores reales.
3. Rotar `DJANGO_SECRET_KEY` únicamente cuando puedas invalidar sesiones activas (ventana de mantenimiento breve).
4. Rotar tokens compartidos (INTERNAL / REGISTRO) coordinando clientes que los consumen.
5. Evitar reutilizar la misma contraseña de base de datos en distintos entornos.
6. Para producción, almacenar secretos fuera del repositorio (ej: Docker secrets, vault, variables orquestador).

## Procedimiento de rotación (ejemplo DJANGO_SECRET_KEY)

1. Generar nueva clave: `python -c "import secrets;print(secrets.token_urlsafe(64))"`.
2. Actualizar variable en el almacén seguro (.env del servidor o secret manager).
3. Hacer `docker compose down` (o `restart`) del servicio `app`.
4. Verificar acceso y caducidad de sesiones antiguas (los usuarios deberán volver a iniciar sesión).

## Tokens internos

Estos tokens son mecanismos de integración ligera. No sustituyen un sistema de autenticación robusto a largo plazo. Plan futuro: reemplazar con OAuth2 / JWT de servicio o firma HMAC con expiración.

## Validaciones automáticas

`central/settings.py` lanza error si arranca en modo no DEBUG con la clave insegura por defecto.

## Checklist rápido antes de desplegar

- [ ] `.env` no contiene marcadores como REEMPLAZAR_
- [ ] `DJANGO_SECRET_KEY` > 50 chars y no reutilizada.
- [ ] `POSTGRES_PASSWORD` fuerte (longitud >= 20).
- [ ] Tokens internos hex de 64 caracteres.
- [ ] `SERVICE_JWT_SECRET` definido y distinto a claves anteriores.
- [ ] `ENABLE_HSTS=True` (si el dominio ya sirve por HTTPS estable).

## Futuras mejoras

- Integrar gestor de secretos (AWS SSM, Hashicorp Vault o Docker Swarm secrets).
- Añadir rotación automática y aviso programado.
