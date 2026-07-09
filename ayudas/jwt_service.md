# JWT Service-to-Service

Autenticación ligera entre servicios internos (por ejemplo registro -> central) sin compartir un token estático.

## Configuración
Variables en `central/settings.py` (sobre-escribir en `.env`):
- `SERVICE_JWT_SECRET` (secreto HMAC) – rotar periódicamente.
- `SERVICE_JWT_ALG` (default HS256)
- `SERVICE_JWT_TTL_SECONDS` (default 300)
- `SERVICE_JWT_AUDIENCE` (default cocogum-central)
- `SERVICE_JWT_ISSUER` (default cocogum-central)

## Generación de Token (Python)
```python
from core.jwt_utils import create_service_jwt

token = create_service_jwt('registro-service')
print(token)
```

## Llamada a endpoint protegido
```bash
curl -H "Authorization: Bearer $TOKEN" https://cocogum.com.co/api/internal/ping/
```

Respuesta:
```json
{ "status": "ok", "aud": "cocogum-central", "iss": "cocogum-central", "sub": "registro-service", "exp": 1712345678 }
```

## Manejo de Expiración
Si el token expira (401), generar un nuevo JWT. Evitar TTLs demasiado largos.

## Rotación de Secreto
1. Introducir nuevo secreto en variable `SERVICE_JWT_SECRET_NEXT` (futuro, no implementado) y permitir validación dual.
2. Cambiar consumidores para firmar con el nuevo.
3. Promover nuevo secreto a principal y retirar anterior.

## Futuro
- Validación dual de claves (rolling secrets)
- Inclusión de claim `service_roles` para granularidad futura.
- Endpoint de introspección opcional.
