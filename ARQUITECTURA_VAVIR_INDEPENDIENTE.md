# ARQUITECTURA VAVIR INDEPENDIENTE + AUTH SERVICE

## Resumen Ejecutivo

Esta arquitectura implementa un sistema de **Valores Virtuales (VAVIR) completamente independiente** que puede continuar funcionando incluso si COCOGUM Central falla. El sistema replica la infraestructura bancaria actual con verificación máquina-máquina entre municipios.

## Principios de Diseño

### 🛡️ **Resiliencia ante Ataques**
- **VAVIR independiente**: Funciona sin COCOGUM Central
- **Auth Service autónomo**: Acceso directo a DB para certificación
- **Verificación municipal**: Cada transacción validada por municipio origen
- **Redundancia**: Múltiples puntos de fallo eliminados

### 🏦 **Modelo Bancario Descentralizado**
- **Código CEP**: Cada afiliado vinculado a su municipio
- **Verificación M2M**: Comunicación máquina-máquina como bancos
- **Autorización distribuida**: Cada municipio autoriza a sus afiliados
- **Contabilidad local**: Cada municipio lleva registro de sus VAVIR

## Arquitectura del Sistema

```
┌─────────────────────────────────────────────────────────────┐
│                    STACK VAVIR INDEPENDIENTE                │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────┐     │
│  │ API Gateway │  │ Auth Service │  │ VAVIR Service   │     │
│  │ (Nginx)     │◄─┤ (FastAPI)    │◄─┤ (FastAPI)       │     │
│  │ Port: 443   │  │ Port: 9002   │  │ Port: 9001      │     │
│  └─────────────┘  └──────────────┘  └─────────────────┘     │
│         │                │                    │             │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────┐     │
│  │   Redis     │  │ COCOGUM DB   │  │ VAVIR DB        │     │
│  │ (Cache)     │  │ (Certificac.)│  │ (Transacciones) │     │
│  └─────────────┘  └──────────────┘  └─────────────────┘     │
└─────────────────────────────────────────────────────────────┘
           ▲                                    ▲
           │                                    │
    ┌─────────────┐                    ┌─────────────┐
    │ Municipios  │                    │   Países    │
    │ (CEP Codes) │                    │ (Portales)  │
    └─────────────┘                    └─────────────┘
```

## Componentes Principales

### 1. **Auth Service** (Puerto 9002)
**Responsabilidad**: Autenticación empresarial y verificación municipal

#### Funcionalidades:
- **Autenticación EFAM/EMIL/EMPRODEM**: Tokens JWT de 24h
- **Autorización transacciones**: Tokens específicos de 5min
- **Verificación municipal**: Comunicación M2M con municipios
- **Acceso DB COCOGUM**: Solo lectura para certificación

#### Endpoints principales:
```bash
POST /api/v1/auth/company/login              # Login empresa
POST /api/v1/auth/transaction/authorize      # Autorizar transacción  
POST /api/v1/auth/transaction/verify-municipal # Verificar con municipio
GET  /api/v1/auth/affiliate/{id}/balance     # Balance municipal
```

### 2. **VAVIR Service** (Puerto 9001)
**Responsabilidad**: Procesamiento de transacciones con verificación obligatoria

#### Funcionalidades:
- **Transacciones seguras**: Credit, Discount, Transfer
- **Verificación obligatoria**: Cada transacción validada por Auth Service
- **Auditoría completa**: Registro de todas las operaciones
- **Base de datos propia**: Independiente de COCOGUM Central

#### Flujo de transacción:
1. **Recibe solicitud** de transacción
2. **Verifica con Auth Service** (obligatorio)
3. **Auth Service verifica con municipio** (M2M)
4. **Procesa transacción** solo si está autorizada
5. **Notifica completación** al municipio

### 3. **API Gateway** (Puerto 443)
**Responsabilidad**: Exposición controlada y segura a países

#### Funcionalidades:
- **Rate limiting**: Límites por IP y endpoint
- **Autenticación previa**: Verificación antes de VAVIR
- **SSL/TLS**: Comunicación encriptada
- **Logging**: Registro detallado de accesos
- **Filtrado**: Bloqueo de endpoints administrativos

## Flujo de Autenticación CEP

### Proceso de Verificación:

1. **Empresa se autentica** con Auth Service
   ```json
   {
     "company_id": "uuid-empresa",
     "company_type": "EFAM|EMIL|EMPRODEM"
   }
   ```

2. **Auth Service verifica en DB COCOGUM Central**
   - Confirma empresa activa
   - Extrae código CEP del número de afiliado
   - Genera token JWT con datos CEP

3. **Para cada transacción:**
   ```json
   {
     "numero_afiliado": "12345-67890-123",
     "amount": 1000.00,
     "transaction_type": "CREDIT"
   }
   ```

4. **Verificación municipal automática:**
   - Auth Service extrae CEP: `12345`
   - Contacta `https://api.municipio.12345.cocogum.org`
   - Verifica autoridad del afiliado
   - Confirma límites y estado

5. **Solo si todo es válido:**
   - Se genera token de transacción
   - VAVIR procesa la operación
   - Se notifica completación al municipio

## Configuración de Despliegue

### Archivo docker-compose.vavir.yml
```bash
# Levantar stack VAVIR independiente
docker-compose -f docker-compose.vavir.yml up -d

# Ver logs específicos
docker-compose -f docker-compose.vavir.yml logs -f vavir
docker-compose -f docker-compose.vavir.yml logs -f auth-service
```

### Variables de entorno (.env.vavir)
```bash
# Base de datos independiente
VAVIR_DB_PASSWORD=secure_password

# Acceso a DB COCOGUM Central (solo lectura)
COCOGUM_DB_PASSWORD=cocogum_db_password

# Secrets JWT
AUTH_JWT_SECRET=auth_jwt_secret
VAVIR_JWT_SECRET=vavir_jwt_secret
```

## Verificación del Sistema

### 1. Health Checks
```bash
# Verificar Auth Service
curl https://vavir.cocogum.org/health/auth

# Verificar VAVIR Service  
curl https://vavir.cocogum.org/health/vavir

# Verificar stack completo
curl https://vavir.cocogum.org/health
```

### 2. Test de autenticación
```bash
# 1. Autenticar empresa
curl -X POST https://vavir.cocogum.org/api/v1/auth/company/login \
  -H "Content-Type: application/json" \
  -d '{"company_id":"empresa-uuid","company_type":"EFAM"}'

# 2. Autorizar transacción
curl -X POST https://vavir.cocogum.org/api/v1/auth/transaction/authorize \
  -H "Authorization: Bearer $COMPANY_TOKEN" \
  -d '{"numero_afiliado":"12345-67890-123","amount":100.0,"transaction_type":"CREDIT"}'
```

### 3. Test de transacción VAVIR
```bash
# Procesar crédito (requiere autenticación previa)
curl -X POST https://vavir.cocogum.org/api/v1/transactions/credit \
  -H "Authorization: Bearer $TRANSACTION_TOKEN" \
  -d '{"to_account_id":"uuid","amount":"100.00","description":"Test","numero_afiliado":"12345-67890-123"}'
```

## Resiliencia y Continuidad

### Escenarios de Falla:

1. **COCOGUM Central caído**:
   ✅ **VAVIR sigue funcionando**
   ✅ **Auth Service usa cache de Redis**
   ✅ **Transacciones continúan**
   ⚠️ **No nuevas empresas hasta reconexión**

2. **Auth Service caído**:
   ❌ **Nuevas transacciones bloqueadas**
   ✅ **VAVIR mantiene datos existentes**
   ✅ **Restart automático con Docker**

3. **Base de datos VAVIR caída**:
   ❌ **Transacciones pausadas**
   ✅ **Auth Service sigue funcionando**
   ✅ **Backup automático restaura datos**

4. **Red municipio específico caída**:
   ❌ **Transacciones de ESE municipio pausadas**
   ✅ **Otros municipios siguen funcionando**
   ✅ **Retry automático con backoff**

### Backup y Recuperación:
```bash
# Backup automático diario
0 2 * * * docker exec vavir-db pg_dump vavir_db > /backups/vavir_$(date +%Y%m%d).sql

# Restauración
docker exec -i vavir-db psql vavir_db < /backups/vavir_backup.sql
```

## Monitoreo y Alertas

### Métricas clave:
- **Transacciones por segundo**
- **Tiempo de respuesta Auth Service**
- **Tasa de éxito verificación municipal**
- **Errores de autenticación**
- **Conexiones activas por país**

### Logs importantes:
```bash
# Auth Service - verificaciones municipales
tail -f /var/log/vavir/auth_service.log | grep "municipal_verification"

# VAVIR - transacciones procesadas
tail -f /var/log/vavir/vavir_service.log | grep "transaction_completed"

# Gateway - accesos por país
tail -f /var/log/nginx/vavir_gateway_access.log
```

## Seguridad

### Capas de protección:
1. **API Gateway**: Rate limiting, SSL, headers seguridad
2. **Auth Service**: JWT tokens, verificación municipal
3. **VAVIR**: Validación obligatoria, auditoría completa
4. **Network**: Redes Docker aisladas
5. **Database**: Accesos mínimos necesarios

### Principios aplicados:
- **Zero Trust**: Toda comunicación autenticada
- **Least Privilege**: Accesos mínimos
- **Defense in Depth**: Múltiples capas
- **Audit Everything**: Registro completo

## Ventajas de esta Arquitectura

### ✅ **Resiliencia Total**
- VAVIR funciona sin COCOGUM Central
- Múltiples puntos de falla eliminados
- Recuperación automática

### ✅ **Escalabilidad Municipal**
- Cada municipio gestiona sus afiliados
- Verificación distribuida
- Carga balanceada

### ✅ **Seguridad Bancaria**
- Verificación M2M estándar
- Tokens temporales específicos
- Auditoría completa

### ✅ **Facilidad Operativa**
- Deploy independiente
- Monitoreo específico
- Backup automático

Esta arquitectura garantiza que el sistema VAVIR pueda resistir ataques dirigidos a COCOGUM Central y continuar proporcionando servicios críticos a los países de manera ininterrumpida.