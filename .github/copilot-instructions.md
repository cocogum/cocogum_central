# Copilot Instructions: COCOGUM Central + VAVIR

## Arquitectura de Alto Nivel

Este es un **sistema de 7 contenedores completamente independientes**: COCOGUM Central + 6 Portales País + VAVIR Independiente. Cada contenedor tiene su propio Traefik y opera de forma autónoma.

**🏗️ Arquitectura Multi-Contenedor:**
```
Nginx Frontal (Host: 80/443)
    ├─ cocogum.org → Traefik:8080 → App:8100
    ├─ cocogum.com.co → Traefik:8180 → App:8000
    ├─ cocogum.com.br → Traefik:8280 → App:8200 (futuro)
    ├─ cocogum.com.ec → Traefik:8380 → App:8300 (futuro)
    ├─ cocogum.com.ve → Traefik:8480 → App:8400 (futuro)
    ├─ cocogum.com.mx → Traefik:8580 → App:8500 (futuro)
    └─ cocogum.com.pe → Traefik:8680 → App:8600 (futuro)
```

**🏛️ COCOGUM Central Stack:**
- Django 5 + DRF (puerto 8100)
- Traefik independiente (puertos 8080/8443)
- PostgreSQL (`db` service)
- Microservicios FastAPI: `services/registro/`, `fastapi_app/`

**🇨🇴 Portal País Stack (ejemplo: Colombia):**
- Django + Apps país-específicas (puerto 8000)
- Traefik independiente (puertos 8180/8543)
- PostgreSQL dual (usuarios + afiliados)
- FastAPI país-específico

**🛡️ VAVIR Independiente Stack** (archivo: `docker-compose.vavir.yml`):
- Auth Service (puerto 9002) - Verificación municipal CEP
- VAVIR Service (puerto 9001) - Transacciones valores virtuales
- API Gateway (Nginx puerto 443) - Rate limiting + SSL
- PostgreSQL independiente (`vavir-db`)
- Redis (cache verificaciones municipales)

**Principios clave:** 
- Cada contenedor es **completamente independiente**
- Un problema en un contenedor **NO afecta a los demás**
- Cada Traefik escucha en **puertos únicos** (no compartidos)
- Nginx frontal del host enruta por dominio a Traefik internos
- VAVIR opera independientemente de COCOGUM Central

## Archivos Críticos Antes de Cambios

```
central/settings.py          # Configuración Django, JWT, tokens internos
docker-compose.yml           # Stack COCOGUM (app, fastapi, db, traefik)
docker-compose.vavir.yml     # Stack VAVIR independiente
api/views.py                 # Endpoints DRF + headers X-Internal-Auth
api/auth.py                  # ServiceJWTAuthentication para S2S
core/jwt_utils.py            # create_service_jwt(), decode_service_jwt()
core/audit.py                # audit_log() para acciones en Participant/Roles
services/vavir/              # Servicio valores virtuales (FastAPI)
services/auth-service/       # Autenticación empresas + verificación CEP
services/registro/           # Microservicio registro (FastAPI legacy)
.env.example                 # Template secretos y configuración
```

Documentación arquitectura: `ARQUITECTURA_VAVIR_INDEPENDIENTE.md`, `docs/arquitectura.md`, `ayudas/jwt_service.md`

## Flujos de Trabajo Desarrollador

### Desarrollo Local (COCOGUM Central)
```bash
# Levantar stack principal
docker compose -f docker-compose.local.yml up --build -d

# Migraciones Django
docker compose -f docker-compose.local.yml exec app python manage.py migrate

# Crear superusuario
docker compose -f docker-compose.local.yml exec app python manage.py createsuperuser

# Tests Django
docker compose -f docker-compose.local.yml exec app python manage.py test -v 2

# Entrar a shell Django
docker compose -f docker-compose.local.yml exec app python manage.py shell
```

### VAVIR Independiente (Sistema Crítico)
```bash
# Despliegue automatizado completo
./deploy_vavir.sh

# Solo tests sin desplegar
./deploy_vavir.sh --test-only

# Levantar stack VAVIR manualmente
docker-compose -f docker-compose.vavir.yml up -d --build

# Ver logs en tiempo real
docker-compose -f docker-compose.vavir.yml logs -f auth-service vavir

# Health checks
curl -k https://localhost/health  # API Gateway
curl http://localhost:9002/health # Auth Service
curl http://localhost:9001/health # VAVIR Service
```

### Producción
```bash
# Crear red compartida (una vez)
docker network create web

# Despliegue producción
docker compose -f docker-compose.prod.yml up -d --build

# Verificar certificados Traefik/Let's Encrypt
docker logs traefik | grep -i acme
```

## Patrones de Autenticación (CRÍTICO)

**Dos mecanismos coexisten - NO reemplazar sin ruta de migración:**

### 1. Token Interno Compartido (Legacy)
Usado por endpoints internos y microservicios legacy:
```python
# En api/views.py
authentication_classes = []  # Sin DRF auth
token = request.headers.get('X-Internal-Auth')
if token != settings.INTERNAL_SHARED_TOKEN:
    return Response({'detail': 'Unauthorized'}, status=401)
```

Ejemplo llamada (services/registro → central):
```python
headers = {"X-Internal-Auth": config.INTERNAL_SHARED_TOKEN}
response = requests.post(central_url, json=data, headers=headers)
```

### 2. JWT Service-to-Service (Moderno)
Para comunicación entre servicios con claims:
```python
# Crear token
from core.jwt_utils import create_service_jwt
token = create_service_jwt('registro-service', extra_claims={'scope': 'write'})

# Verificar en endpoint (api/auth.py)
from api.auth import ServiceJWTAuthentication
authentication_classes = [ServiceJWTAuthentication]
# request.auth contendrá los claims decodificados
```

Configuración en `central/settings.py`:
```python
SERVICE_JWT_SECRET = os.getenv('SERVICE_JWT_SECRET')
SERVICE_JWT_ALG = 'HS256'
SERVICE_JWT_TTL_SECONDS = 300  # 5 minutos default
SERVICE_JWT_AUDIENCE = 'cocogum-central'
SERVICE_JWT_ISSUER = 'cocogum-central'
```

### 3. Verificación Municipal CEP (VAVIR)
Auth Service extrae código CEP del número afiliado y verifica con municipio:
```python
# Extracción CEP: "12345-67890-123" -> CEP: 12345
# Verificación M2M:
# GET https://api.municipio.12345.cocogum.org/verify-affiliate/12345-67890-123
# Municipio responde: {"valid": true, "transaction_limit": 50000}
# Auth Service genera token transacción temporal (5min)
# VAVIR Service valida token antes de procesar transacción
```

## Convenciones y Patrones Específicos

### Auditoría Obligatoria
Usar `core.audit.audit_log()` en cambios a `Participant`, `GovernanceRole`, transacciones VAVIR:
```python
from core.audit import audit_log
# Actor=None para operaciones internas/system
audit_log(
    actor=request.user if hasattr(request, 'user') else None,
    action='CREATE',  # CREATE|UPDATE|DELETE|ROLE_ASSIGN
    target_model='Participant',
    target_pk=obj.id,
    metadata={'email': obj.email, 'pais': obj.pais}
)
```

Señales automáticas en `core/audit.py` para `Participant` y `GovernanceRole` - no duplicar.

### Gestión Secretos
**Generar tokens seguros** (documentado en `.env.example`):
```bash
# SECRET_KEY (Django)
python -c "import secrets;print(secrets.token_urlsafe(64))"

# INTERNAL_SHARED_TOKEN (64 caracteres hex)
python -c "import secrets;print(secrets.token_hex(32))"

# SERVICE_JWT_SECRET (128 caracteres hex)
python -c "import secrets;print(secrets.token_hex(64))"

# VAVIR_DB_PASSWORD
python -c "import secrets;print(secrets.token_urlsafe(32))"
```

Variables env críticas: `DJANGO_SECRET_KEY`, `INTERNAL_SHARED_TOKEN`, `SERVICE_JWT_SECRET`, `VAVIR_JWT_SECRET`, `VAVIR_DB_PASSWORD`, `ACME_EMAIL`.

### Estructura sys.path Custom
`manage.py` prepone `packages/` al sys.path. Al agregar librerías locales reutilizables, colocar bajo `packages/` (no documentado en requirements.txt).

### Configuración por Entorno
Preferir variables env sobre hardcodear. Ejemplo en `central/settings.py`:
```python
DATABASES = {
    'default': dj_database_url.config(default=os.getenv('DATABASE_URL'))
}
VAVIR_API_URL = os.environ.get('VAVIR_API_URL', 'http://vavir:9001')
```

## Integración y Dependencias

### Servicios Docker
- `app` (Django) - puerto 8100
- `fastapi` (microservicio legacy) - puerto 9000
- `db` (PostgreSQL COCOGUM) - puerto 5432
- `traefik` - puertos 80/443
- `vavir-db` (PostgreSQL independiente)
- `auth-service` (FastAPI) - puerto 9002
- `vavir` (FastAPI) - puerto 9001
- `redis` (cache VAVIR)

### Redes Docker
- `web` (externa) - Traefik + servicios públicos
- `internal` - Comunicación COCOGUM interna
- `vavir_network` - Stack VAVIR aislado
- `cocogum_network` (externa ref `cocogum_central_internal`) - Auth Service → DB COCOGUM (solo lectura)

### Servicio Externo VAVIR
Llamadas desde `api/views.py`:
```python
vavir_api_url = os.environ.get('VAVIR_API_URL', 'http://vavir:9001')
response = requests.get(f"{vavir_api_url}/billetera/usuario/{usuario_id}/")
```

## CI/CD y Testing

Workflow GitHub Actions: `.github/workflows/ci.yml`
```bash
# Ejecuta en CI:
python manage.py check --deploy --fail-level WARNING
python manage.py migrate --noinput
python manage.py test -v 2
bandit -q -r .  # Security scan
pip-audit --progress-spinner=off  # Vulnerability check
```

Tests locales:
```bash
# Django tests
docker compose -f docker-compose.local.yml exec app python manage.py test

# Tests específicos registro
python scripts/test_registro_flow.py

# Validación cruzada
python scripts/test_cross_validation.py
```

## Guía para Agentes de Código

### ✅ HAZ ESTO:
- Usar `core/jwt_utils.py` helpers para nuevas llamadas S2S
- Respetar verificación `INTERNAL_SHARED_TOKEN` en endpoints legacy
- Actualizar `.env.example`, `docs/`, `ayudas/` cuando cambies secretos/despliegue
- Agregar tests en `api/tests.py` para nuevos flujos de autenticación
- Verificar independencia VAVIR - cambios no deben romper aislamiento
- Usar `audit_log()` para cambios en Participant/GovernanceRole
- Probar health checks después de cambios en servicios

### ❌ NO HAGAS ESTO:
- Reemplazar `X-Internal-Auth` sin ruta de migración (muchos servicios dependen)
- Modificar VAVIR Service sin consultar Auth Service (verificación obligatoria)
- Hardcodear secretos - siempre usar variables env
- Ignorar señales de auditoría - duplicar logging
- Cambiar puertos sin actualizar docker-compose y documentación
- Hacer VAVIR dependiente de COCOGUM Central (rompe resiliencia)

### 📝 Archivos a Enlazar en PRs:
`central/settings.py`, `api/views.py`, `api/auth.py`, `core/jwt_utils.py`, `core/audit.py`, `docker-compose.yml`, `docker-compose.vavir.yml`, `services/vavir/`, `services/auth-service/`, `.env.example`

## Referencias Rápidas

- **Stack VAVIR completo:** `ARQUITECTURA_VAVIR_INDEPENDIENTE.md`
- **Manual despliegue VAVIR:** `MANUAL_DESPLIEGUE_VAVIR.md`
- **JWT service-to-service:** `ayudas/jwt_service.md`
- **Gestión secretos:** `ayudas/secrets.md`
- **Health monitoring:** `ayudas/health_monitoring.md`
- **Arquitectura general:** `docs/arquitectura.md`
- **Scripts automatización:** `deploy_vavir.sh`, `backup_vavir.sh`

Para dudas sobre patrones específicos, verificación municipal CEP, o integración VAVIR-Central, consultar documentación en `ayudas/` y `ARQUITECTURA_VAVIR_INDEPENDIENTE.md`.
