# Sistema de Administración VAVIR - Implementación Completa

## 📋 Resumen de Implementación

Se ha implementado un **sistema completo de administración VAVIR** con autenticación JWT, gestión de cuentas y procesamiento de pagos.

## 🏗️ Componentes Creados

### 1. **Autenticación Admin** (`services/vavir/app/api/auth_admin.py`)
- **POST** `/api/v1/auth/admin/login` - Login admin (retorna JWT válido 8 horas)
- **POST** `/api/v1/auth/admin/verify` - Verificar token admin

### 2. **Gestión de Cuentas** (`services/vavir/app/api/admin_accounts.py`)
- **POST** `/api/v1/admin/accounts/create` - Crear cuenta VAVIR para afiliado
- **GET** `/api/v1/admin/accounts/{account_id}` - Detalles de cuenta con estadísticas
- **PUT** `/api/v1/admin/accounts/{account_id}` - Actualizar estado de cuenta
- **POST** `/api/v1/admin/accounts/{account_id}/adjust-balance` - Ajuste manual de saldo
- **GET** `/api/v1/admin/accounts/{account_id}/transactions` - Historial de transacciones
- **GET** `/api/v1/admin/accounts/search/by-affiliate` - Buscar por número de afiliado

### 3. **Procesamiento de Pagos** (`services/vavir/app/api/admin_payments.py`)
- **POST** `/api/v1/admin/payments/create-transfer` - Transferencia entre cuentas
- **POST** `/api/v1/admin/payments/bulk-payment` - Pago masivo a múltiples destinatarios
- **POST** `/api/v1/admin/payments/reverse-transaction` - Reversar transacción (operación crítica)
- **GET** `/api/v1/admin/payments/pending` - Listar pagos pendientes de aprobación

### 4. **Monitoreo Admin** (`services/vavir/app/api/admin.py`)
- **GET** `/api/v1/admin/stats` - Estadísticas del sistema
- **GET** `/api/v1/admin/transactions/recent` - Transacciones recientes
- **GET** `/api/v1/admin/transactions/failed` - Transacciones fallidas
- **POST** `/api/v1/admin/transactions/{id}/retry` - Reintentar transacción
- **POST** `/api/v1/admin/transactions/{id}/cancel` - Cancelar transacción

### 5. **Seguridad** (`services/vavir/app/core/security.py`)
- JWT admin con tiempo de expiración configurable
- Hash SHA256 para contraseñas admin
- Verificación de tokens en todos los endpoints admin

## 🔐 Configuración Inicial

### 1. Generar Password Hash
```bash
# Generar hash SHA256 para contraseña admin
python -c "import hashlib; print(hashlib.sha256('TU_PASSWORD_SEGURO_2025'.encode()).hexdigest())"
```

### 2. Actualizar Variables de Entorno
Editar `.env` o `docker-compose.vavir.yml`:

```bash
# Autenticación Admin VAVIR
VAVIR_ADMIN_USER=admin
VAVIR_ADMIN_PASSWORD_HASH=<hash_generado_arriba>

# JWT Secret para admin (128 caracteres)
VAVIR_JWT_SECRET=$(python -c "import secrets;print(secrets.token_hex(64))")
```

### 3. Reiniciar Stack VAVIR
```bash
# Reiniciar servicios para aplicar cambios
docker-compose -f docker-compose.vavir.yml down
docker-compose -f docker-compose.vavir.yml up -d --build

# Verificar logs
docker-compose -f docker-compose.vavir.yml logs -f vavir
```

## 🧪 Probar Funcionalidad

### 1. Login Admin
```bash
curl -X POST http://localhost:9001/api/v1/auth/admin/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "TU_PASSWORD_SEGURO_2025"
  }'

# Respuesta:
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer",
  "expires_in": 28800
}
```

### 2. Crear Cuenta VAVIR
```bash
# Guardar token en variable
TOKEN="eyJhbGc..."

curl -X POST http://localhost:9001/api/v1/admin/accounts/create \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "affiliate_number": "12345-67890-123",
    "initial_balance": 10000.00
  }'
```

### 3. Buscar Cuenta por Afiliado
```bash
curl -X GET "http://localhost:9001/api/v1/admin/accounts/search/by-affiliate?affiliate_number=12345-67890-123" \
  -H "Authorization: Bearer $TOKEN"
```

### 4. Crear Transferencia
```bash
curl -X POST http://localhost:9001/api/v1/admin/payments/create-transfer \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "from_affiliate": "12345-67890-123",
    "to_affiliate": "54321-09876-543",
    "amount": 500.00,
    "description": "Pago por servicio",
    "payment_type": "transfer"
  }'
```

### 5. Ajustar Saldo Manualmente
```bash
# Obtener account_id de búsqueda anterior
ACCOUNT_ID="uuid-de-cuenta"

curl -X POST "http://localhost:9001/api/v1/admin/accounts/$ACCOUNT_ID/adjust-balance" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 1000.00,
    "reason": "Ajuste por error bancario",
    "adjustment_type": "credit"
  }'
```

### 6. Pago Masivo
```bash
curl -X POST "http://localhost:9001/api/v1/admin/payments/bulk-payment?from_affiliate=12345-67890-123" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "recipients": [
      {"affiliate": "54321-09876-543", "amount": 100.00},
      {"affiliate": "11111-22222-333", "amount": 250.00},
      {"affiliate": "99999-88888-777", "amount": 75.50}
    ],
    "description": "Bonificación mensual empleados"
  }'
```

### 7. Reversar Transacción (CRÍTICO)
```bash
TRANSACTION_ID="uuid-de-transaccion"

curl -X POST "http://localhost:9001/api/v1/admin/payments/reverse-transaction?transaction_id=$TRANSACTION_ID" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "reason": "Error en monto - cliente reportó cobro duplicado"
  }'
```

### 8. Ver Estadísticas
```bash
curl -X GET http://localhost:9001/api/v1/admin/stats \
  -H "Authorization: Bearer $TOKEN"
```

## 📚 Documentación Interactiva

Una vez el servicio esté corriendo, acceder a:

- **Swagger UI:** http://localhost:9001/docs
- **ReDoc:** http://localhost:9001/redoc

### Para usar Swagger UI:
1. Click en botón **"Authorize"** (candado verde arriba a la derecha)
2. Ingresar token en formato: `Bearer <tu_token_jwt>`
3. Click **"Authorize"** y **"Close"**
4. Ahora puedes probar todos los endpoints admin

## 🔒 Seguridad

### Características Implementadas:
- ✅ JWT con expiración de 8 horas
- ✅ Hash SHA256 para contraseñas (mínimo)
- ✅ Verificación de token en todos los endpoints admin
- ✅ Auditoría crítica en operaciones sensibles (ajustes, reversos)
- ✅ Validación de cuentas activas antes de transacciones
- ✅ Metadata de acciones admin en transacciones

### Recomendaciones Producción:
⚠️ **IMPORTANTE para despliegue:**

1. **Usar bcrypt/argon2** en lugar de SHA256:
   ```bash
   pip install passlib[bcrypt]
   ```
   Actualizar `security.py` para usar `PasswordContext`.

2. **HTTPS obligatorio** (Traefik ya configurado):
   - Asegurar `docker-compose.vavir.yml` tenga certificados Let's Encrypt
   - Forzar redirect HTTP → HTTPS

3. **Rotación de tokens**:
   - Implementar refresh tokens
   - Invalidar tokens en logout

4. **Rate limiting**:
   - Nginx gateway ya configurado
   - Ajustar límites según carga esperada

5. **Auditoría completa**:
   - Logs de `logger.critical` van a auditoría
   - Considerar integración con SIEM

## 🔄 Flujo de Trabajo Típico

### Crear cuenta y procesar pago:
```bash
# 1. Login
TOKEN=$(curl -s -X POST http://localhost:9001/api/v1/auth/admin/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"TU_PASSWORD"}' | jq -r '.access_token')

# 2. Crear cuenta origen
curl -X POST http://localhost:9001/api/v1/admin/accounts/create \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"affiliate_number":"12345-67890-123","initial_balance":50000.00}'

# 3. Crear cuenta destino
curl -X POST http://localhost:9001/api/v1/admin/accounts/create \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"affiliate_number":"54321-09876-543","initial_balance":0.00}'

# 4. Ejecutar transferencia
curl -X POST http://localhost:9001/api/v1/admin/payments/create-transfer \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{
    "from_affiliate":"12345-67890-123",
    "to_affiliate":"54321-09876-543",
    "amount":1500.00,
    "description":"Pago servicios profesionales nov 2025"
  }'

# 5. Verificar saldos
curl -X GET "http://localhost:9001/api/v1/admin/accounts/search/by-affiliate?affiliate_number=12345-67890-123" \
  -H "Authorization: Bearer $TOKEN" | jq '.balance'
```

## 📊 Estructura de Respuestas

### Cuenta Creada:
```json
{
  "success": true,
  "account_id": "550e8400-e29b-41d4-a716-446655440000",
  "affiliate_number": "12345-67890-123",
  "balance": 10000.00,
  "is_active": true,
  "created_at": "2025-11-10T15:30:00"
}
```

### Transferencia Completada:
```json
{
  "success": true,
  "transaction_id": "660e8400-e29b-41d4-a716-446655440001",
  "from_account": {
    "affiliate": "12345-67890-123",
    "new_balance": 8500.00
  },
  "to_account": {
    "affiliate": "54321-09876-543",
    "new_balance": 1500.00
  },
  "amount": 1500.00,
  "status": "completed",
  "warning": null
}
```

### Estadísticas:
```json
{
  "total_accounts": 250,
  "active_accounts": 230,
  "total_transactions": 1540,
  "total_volume": 2500000.00,
  "pending_transactions": 12,
  "failed_transactions": 8,
  "success_rate": 99.48
}
```

## 🐛 Troubleshooting

### Error: "Invalid credentials"
- Verificar que password hash esté correctamente generado
- Verificar variables de entorno en contenedor:
  ```bash
  docker-compose -f docker-compose.vavir.yml exec vavir env | grep VAVIR_ADMIN
  ```

### Error: "Token expired"
- Tokens expiran en 8 horas
- Ejecutar login nuevamente para obtener nuevo token

### Error: "Database connection failed"
- Verificar que `vavir-db` esté corriendo:
  ```bash
  docker-compose -f docker-compose.vavir.yml ps
  ```
- Revisar logs de PostgreSQL:
  ```bash
  docker-compose -f docker-compose.vavir.yml logs vavir-db
  ```

### Error: "Account not found"
- Verificar formato de affiliate_number (CEP-AFFILIATE-CHECK)
- Buscar cuenta por ID en lugar de affiliate:
  ```bash
  curl -X GET http://localhost:9001/api/v1/admin/accounts/{account_id} \
    -H "Authorization: Bearer $TOKEN"
  ```

## 📝 Próximos Pasos

### Opcional - Interfaz Web Django:
Si deseas crear interfaz gráfica en navegador (además de `/docs`):

1. Crear templates en `templates/admin/vavir/`:
   - `login.html` - Formulario login admin
   - `dashboard.html` - Panel principal con stats
   - `accounts.html` - Listado y creación de cuentas
   - `payments.html` - Formulario transferencias y pagos masivos

2. Crear views en `core/vavir_admin.py`:
   - `admin_login_view()` - Login y guardar token en sesión
   - `admin_dashboard_view()` - Dashboard con llamadas a API VAVIR
   - `admin_accounts_view()` - Gestión de cuentas
   - `admin_payments_view()` - Procesamiento de pagos

3. Actualizar `central/urls.py`:
   ```python
   path('admin/vavir/', include('core.vavir_admin_urls')),
   ```

**NOTA:** Con `/docs` tienes funcionalidad completa inmediatamente. La interfaz Django es opcional.

## ✅ Checklist de Producción

- [ ] Cambiar password admin a valor seguro (min 16 caracteres)
- [ ] Generar nuevo `VAVIR_JWT_SECRET` (128+ caracteres)
- [ ] Actualizar hash SHA256 → bcrypt/argon2
- [ ] Verificar certificados SSL Traefik activos
- [ ] Probar flujo completo: login → crear cuenta → transferencia → reverso
- [ ] Configurar backup automático PostgreSQL VAVIR
- [ ] Habilitar monitoreo logs críticos (ajustes, reversos)
- [ ] Documentar procedimientos de emergencia (reversos, desactivar cuentas)
- [ ] Capacitar equipo admin en uso de `/docs` o interfaz web

## 📞 Soporte

Para dudas sobre implementación:
- Documentación arquitectura: `ARQUITECTURA_VAVIR_INDEPENDIENTE.md`
- Manual despliegue: `MANUAL_DESPLIEGUE_VAVIR.md`
- Guía JWT: `ayudas/jwt_service.md`
- Health monitoring: `ayudas/health_monitoring.md`
