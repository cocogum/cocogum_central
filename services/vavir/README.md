# VAVIR - Valores Virtuales

## Descripción
VAVIR es el microservicio de Valores Virtuales de COCOGUM, diseñado para manejar todas las transacciones de descuentos y acreditaciones de forma segura e invisible al público.

## Características

### 🔒 Seguridad
- **Invisible al público**: No expuesto a través de Traefik, solo comunicación interna
- **Autenticación JWT**: Para todas las operaciones de la API
- **Token compartido interno**: Para comunicación S2S con COCOGUM Central
- **Base de datos independiente**: PostgreSQL dedicado para transacciones VAVIR

### ⚡ Performance
- **FastAPI**: Framework de alta performance para APIs
- **PostgreSQL**: Base de datos optimizada para transacciones
- **Logging estructurado**: Para monitoreo y debugging
- **Health checks**: Verificación automática de salud del servicio

### 🏗️ Arquitectura
- **Microservicio independiente**: Completamente separado de COCOGUM Central
- **Docker containerizado**: Fácil despliegue y escalabilidad  
- **Red interna**: Comunicación solo con servicios autorizados
- **Auditoría completa**: Registro de todas las operaciones

## Modelos de Datos

### VavirAccount
- **Cuentas de usuarios**: Personal, Community, Business, System
- **Balances múltiples**: VAVIR, Discount, Credit
- **Límites configurables**: Diarios y mensuales
- **Metadatos**: Información adicional personalizable

### VavirTransaction
- **Tipos**: Credit, Discount, Transfer, Redemption, Refund, Adjustment
- **Estados**: Pending, Processing, Completed, Failed, Cancelled, Reversed
- **Auditoría**: Tracking completo de todas las transacciones
- **Referencias**: Externa e interna para trazabilidad

### VavirDiscount
- **Códigos únicos**: Generación automática
- **Configuración flexible**: Porcentajes, límites, categorías
- **Restricciones**: Geográficas, temporales, de uso
- **Transferibilidad**: Opcional entre usuarios

### VavirAuditLog
- **Registro completo**: Todas las operaciones
- **Actores**: Usuario, Sistema, API
- **Cambios**: Before/After values
- **Contexto**: Información adicional de la operación

## API Endpoints

### Cuentas (`/api/v1/accounts`)
- `POST /` - Crear cuenta (solo interno)
- `GET /me` - Mi información
- `GET /{account_id}` - Cuenta específica (solo interno)
- `GET /holder/{holder_id}` - Cuentas por titular (solo interno)
- `GET /me/balance` - Mi balance
- `PUT /{account_id}/activate` - Activar cuenta (solo interno)
- `PUT /{account_id}/verify` - Verificar cuenta (solo interno)

### Transacciones (`/api/v1/transactions`)
- `POST /credit` - Acreditación (solo interno)
- `POST /discount` - Aplicar descuento (solo interno)  
- `POST /transfer` - Transferencia (solo interno)
- `GET /me` - Mis transacciones
- `GET /{transaction_id}` - Transacción específica (solo interno)
- `PUT /{transaction_id}/cancel` - Cancelar transacción (solo interno)

### Descuentos (`/api/v1/discounts`)
- `POST /` - Crear descuento (solo interno)
- `POST /use` - Usar descuento
- `GET /validate/{code}` - Validar código
- `GET /me` - Mis descuentos
- `GET /{discount_id}` - Descuento específico (solo interno)

## Configuración

### Variables de Entorno
```bash
# Base de datos VAVIR
DATABASE_URL=postgresql://vavir:password@vavir-db:5432/vavir_db

# JWT para comunicación
VAVIR_JWT_SECRET=your-secret-key
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30

# Token compartido interno
INTERNAL_SHARED_TOKEN=shared-secret-token

# Configuración de aplicación
LOG_LEVEL=INFO
AUDIT_ENABLED=true

# Límites de transacciones
MAX_TRANSACTION_AMOUNT=1000000.0
MIN_TRANSACTION_AMOUNT=0.01
MAX_DISCOUNT_PERCENTAGE=50.0
```

### Docker Compose
VAVIR se ejecuta en su propio contenedor con:
- **Puerto interno**: 9001 (no expuesto públicamente)
- **Red**: `vavir_internal` + `internal` (para S2S)
- **Dependencias**: Base de datos VAVIR independiente
- **Health checks**: Verificación automática

## Comunicación S2S

### Desde COCOGUM Central a VAVIR
```python
import httpx
from core.jwt_utils import create_service_jwt

# Crear token JWT para comunicación S2S
token = create_service_jwt('cocogum-central')

# Llamar a VAVIR
async with httpx.AsyncClient() as client:
    response = await client.post(
        "http://vavir:9001/api/v1/transactions/credit",
        json={
            "to_account_id": "uuid-here",
            "amount": "100.00",
            "description": "Acreditación desde COCOGUM"
        },
        headers={"Authorization": f"Bearer {token}"}
    )
```

### Autenticación Interna
- **Header**: `Authorization: Bearer <internal-shared-token>`
- **Endpoints internos**: Solo accesibles con token compartido
- **Endpoints de usuario**: Requieren JWT de usuario válido

## Monitoreo

### Health Checks
- `GET /health` - Estado general del servicio
- `GET /health/db` - Conectividad de base de datos

### Logging
- **Estructurado**: JSON format para parsing automático
- **Niveles**: DEBUG, INFO, WARNING, ERROR
- **Contexto**: Request/response tracking, timing

### Métricas
- Transacciones por segundo
- Latencia de API
- Errores y excepciones
- Estado de base de datos

## Seguridad

### Principios
1. **Zero Trust**: Toda comunicación debe ser autenticada
2. **Least Privilege**: Acceso mínimo necesario
3. **Defense in Depth**: Múltiples capas de seguridad
4. **Audit Everything**: Registro completo de operaciones

### Protecciones
- **No exposición pública**: Sin labels de Traefik
- **Autenticación obligatoria**: Todos los endpoints protegidos
- **Validación estricta**: Esquemas Pydantic para entrada
- **Rate limiting**: Protección contra abuso
- **Encrypted storage**: Datos sensibles hasheados

## Desarrollo

### Estructura del Proyecto
```
services/vavir/
├── app/
│   ├── api/           # Endpoints FastAPI
│   ├── core/          # Configuración y seguridad
│   ├── models/        # Modelos SQLAlchemy
│   ├── services/      # Lógica de negocio
│   ├── schemas.py     # Esquemas Pydantic
│   └── main.py        # Aplicación FastAPI
├── Dockerfile         # Imagen Docker
├── requirements.txt   # Dependencias Python
└── entrypoint.sh     # Script de inicio
```

### Testing
```bash
# Ejecutar desde directorio del proyecto
cd services/vavir
python -m pytest tests/
```

### Deployment
```bash
# Build y deploy con Docker Compose
docker compose build vavir
docker compose up -d vavir
```

## Troubleshooting

### Problemas Comunes

1. **Error de conexión a BD**
   - Verificar que `vavir-db` esté funcionando
   - Comprobar credenciales en variables de entorno

2. **Token inválido**
   - Verificar `INTERNAL_SHARED_TOKEN` en ambos servicios
   - Comprobar formato JWT y expiración

3. **Transacción fallida**
   - Revisar logs de auditoría
   - Verificar balances de cuenta
   - Comprobar estado de cuenta (activa/verificada)

### Logs Útiles
```bash
# Ver logs del servicio VAVIR
docker compose logs -f vavir

# Ver logs de base de datos VAVIR
docker compose logs -f vavir-db

# Verificar salud del servicio
curl http://localhost:9001/health
```