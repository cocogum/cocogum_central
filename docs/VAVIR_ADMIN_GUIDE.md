# Guía de Administración VAVIR

## 🎯 Descripción General

El sistema de administración VAVIR permite a los superusuarios de Django Central gestionar cuentas, procesar pagos y monitorear transacciones del microservicio VAVIR (Valores Virtuales) a través de una interfaz web segura.

**Características clave:**
- ✅ Autenticación backend-only (credenciales NUNCA expuestas en navegador)
- ✅ JWT tokens temporales (8 horas de validez)
- ✅ Gestión completa de cuentas VAVIR
- ✅ Procesamiento de pagos y transferencias
- ✅ Monitor en tiempo real de transacciones
- ✅ Dashboard con estadísticas del sistema
- ✅ Auditoría completa de operaciones admin

---

## 🏗️ Arquitectura del Sistema

```
┌─────────────────────────────────────────────────────────────┐
│  Navegador Usuario (Superadmin Django)                      │
│  Solo recibe HTML/CSS/JS - NUNCA ve credenciales            │
└───────────────┬─────────────────────────────────────────────┘
                │
                │ HTTPS (autenticado con sesión Django)
                ▼
┌─────────────────────────────────────────────────────────────┐
│  Django Central (views.py - Backend)                         │
│  - Valida @login_required + @user_passes_test(is_superuser) │
│  - Extrae VAVIR_ADMIN_USER/PASSWORD desde settings.py       │
│  - POST a FastAPI /auth/admin/login                          │
│  - Recibe JWT token (válido 8h)                              │
│  - Usa token para llamadas a API admin VAVIR                 │
└───────────────┬─────────────────────────────────────────────┘
                │
                │ HTTP interno (red Docker internal)
                ▼
┌─────────────────────────────────────────────────────────────┐
│  FastAPI VAVIR Microservice (puerto 9001)                    │
│  - /auth/admin/login → Valida credenciales (SHA256)          │
│  - /api/v1/admin/* → Endpoints protegidos con JWT            │
│  - Retorna JSON con datos de cuentas/transacciones           │
└─────────────────────────────────────────────────────────────┘
```

**Flujo de autenticación:**
1. Superusuario accede a `/vavir/admin/panel/` (autenticado en Django)
2. Django backend llama `get_admin_token()` → POST a VAVIR `/auth/admin/login`
3. VAVIR valida `ADMIN_USERNAME` y `ADMIN_PASSWORD_HASH` (SHA256)
4. VAVIR retorna JWT token válido por 8 horas
5. Django backend usa token en header `Authorization: Bearer <token>` para todas las llamadas API
6. Usuario ve resultados renderizados en HTML - NUNCA ve credenciales ni tokens

---

## 🔐 Configuración de Seguridad

### 1. Variables de Entorno Requeridas

#### Django Central (`.env`):
```bash
# Credenciales admin VAVIR (backend-only)
VAVIR_API_URL=http://vavir:9001
VAVIR_ADMIN_USER=admin_vavir
VAVIR_ADMIN_PASSWORD=<password_en_texto_plano>  # Django lo usa para autenticar con FastAPI
```

#### FastAPI VAVIR (`services/vavir/.env`):
```bash
# Credenciales admin VAVIR (hash SHA256)
ADMIN_USERNAME=admin_vavir
ADMIN_PASSWORD_HASH=<SHA256_del_password>  # FastAPI valida contra este hash
VAVIR_JWT_SECRET=<secret_128_hex>
```

### 2. Generar Password Hash

Para coordinar credenciales entre Django y FastAPI:

```python
# En Python shell
import hashlib

password = "mi_password_super_seguro"  # El mismo que pones en Django .env
password_hash = hashlib.sha256(password.encode()).hexdigest()
print(password_hash)

# Copiar este hash a services/vavir/.env como ADMIN_PASSWORD_HASH
```

**IMPORTANTE:** 
- Django guarda `VAVIR_ADMIN_PASSWORD` en texto plano (solo backend accede)
- FastAPI guarda `ADMIN_PASSWORD_HASH` (SHA256)
- Ambos deben corresponder al mismo password

### 3. Seguridad del Token JWT

El token JWT contiene:
- `sub`: username del admin
- `role`: "admin"
- `exp`: timestamp de expiración (8 horas)
- Firmado con `VAVIR_JWT_SECRET` (HS256)

**Validación automática:**
- FastAPI verifica firma y expiración en cada request a endpoints `/admin/*`
- Tokens expirados rechazan con `401 Unauthorized`
- Django llama `get_admin_token()` automáticamente en cada vista (gestiona renovación)

---

## 📋 URLs y Vistas Disponibles

### Panel Principal
**URL:** `/vavir/admin/panel/`  
**Vista:** `panel_control(request)`  
**Requiere:** `@login_required` + `@user_passes_test(is_superuser)`

**Funcionalidad:**
- Dashboard con estadísticas generales (cuentas activas, transacciones, volumen)
- Lista de transacciones recientes (últimas 50)
- Lista de transacciones fallidas (requieren atención)
- Botones de acceso rápido a otras secciones

**Endpoints FastAPI llamados:**
- `GET /api/v1/admin/stats` → Estadísticas del sistema
- `GET /api/v1/admin/transactions/recent?limit=50` → Transacciones recientes
- `GET /api/v1/admin/transactions/failed?limit=20` → Transacciones fallidas

---

### Gestión de Cuentas
**URL:** `/vavir/admin/cuentas/`  
**Vista:** `gestionar_cuentas(request)`

**Funcionalidad:**
- Listar todas las cuentas VAVIR (con paginación)
- Filtros por número de cuenta, estado, usuario
- Acciones: Ver detalles, Editar, Bloquear cuenta

**Endpoints FastAPI llamados:**
- `GET /api/v1/admin/accounts?skip=0&limit=50&is_active=true`

**Template:** `templates/vavir/cuentas.html`

---

### Crear Cuenta
**URL:** `/vavir/admin/cuentas/crear/`  
**Vista:** `crear_cuenta(request)` (GET y POST)

**Funcionalidad:**
- Formulario para crear nueva cuenta VAVIR
- Campos: user_id, balance_inicial, transaction_limit, cep_code, account_type, notas
- Validación y creación en backend VAVIR

**Endpoints FastAPI llamados (POST):**
- `POST /api/v1/admin/accounts/create` con payload:
  ```json
  {
    "user_id": "12345",
    "balance": 0.0,
    "transaction_limit": 50000.0,
    "account_type": "standard",
    "is_active": true,
    "notes": "Cuenta creada desde admin Django"
  }
  ```

**Auditoría:**
- Registra acción con `logger.critical()` (admin, user_id, timestamp)

**Template:** `templates/vavir/crear_cuenta.html`

---

### Procesar Pago
**URL:** `/vavir/admin/pagos/procesar/`  
**Vista:** `procesar_pago(request)` (GET y POST)

**Funcionalidad:**
- Formulario para procesar pago manual
- Campos: from_account, to_account, amount, description, notes
- Ejecución inmediata de transacción

**Endpoints FastAPI llamados (POST):**
- `POST /api/v1/admin/payments/process` con payload:
  ```json
  {
    "from_account": "12345-67890-123",
    "to_account": "54321-09876-456",
    "amount": 5000.0,
    "description": "Pago manual procesado por admin",
    "metadata": {
      "processed_by": "admin_user",
      "reason": "Ajuste manual"
    }
  }
  ```

**Auditoría:**
- Registra con `logger.critical()` (admin, accounts, amount, reason)

**Template:** `templates/vavir/procesar_pago.html` (pendiente crear)

---

### Monitor de Transacciones
**URL:** `/vavir/admin/monitor/`  
**Vista:** `monitor_transacciones(request)`

**Funcionalidad:**
- Vista en tiempo real de transacciones
- Auto-refresh cada 30 segundos (configurable)
- Estadísticas: completadas hoy, pendientes, fallidas, tasa de éxito
- Filtros: estado, tipo, cuenta, monto mínimo
- Acciones rápidas: Ver detalles, Reintentar (si fallida)

**Endpoints FastAPI llamados:**
- `GET /api/v1/admin/stats` → Estadísticas para cards superiores
- `GET /api/v1/admin/transactions/recent?limit=100` → Tabla principal

**Template:** `templates/vavir/monitor.html`

**JavaScript:**
- Auto-refresh toggle (checkbox)
- Filtros dinámicos
- Funciones `viewDetails(txId)`, `retryTx(txId)` (AJAX pendiente)

---

### Estado del Sistema
**URL:** `/vavir/admin/estado/`  
**Vista:** `estado_sistema(request)`

**Funcionalidad:**
- Health check detallado del sistema VAVIR
- Estado de base de datos (conexión, última transacción)
- Estado de procesamiento (transacciones pendientes, carga)
- Timestamp de última verificación

**Endpoints FastAPI llamados:**
- `GET /api/v1/admin/health/detailed` → Información completa de salud

**Template:** `templates/vavir/estado.html` (pendiente crear)

---

## 🛠️ Funciones Helper Backend

### `get_admin_token()`

**Ubicación:** `vavir/views.py`

**Propósito:** Obtener JWT token de autenticación admin desde FastAPI (backend-only)

**Código:**
```python
def get_admin_token():
    """
    Obtiene token JWT de administrador desde VAVIR FastAPI.
    Esta función NUNCA expone credenciales al navegador.
    """
    try:
        response = requests.post(
            f"{settings.VAVIR_API_URL}/api/v1/auth/admin/login",
            json={
                "username": settings.VAVIR_ADMIN_USER,
                "password": settings.VAVIR_ADMIN_PASSWORD
            },
            timeout=5
        )
        response.raise_for_status()
        data = response.json()
        return data.get('access_token')
    except Exception as e:
        logger.error(f"Error obteniendo token admin VAVIR: {str(e)}")
        return None
```

**Uso en vistas:**
```python
def panel_control(request):
    admin_token = get_admin_token()
    if not admin_token:
        return render(request, 'vavir/error.html', {
            'error': 'No se pudo autenticar con el servicio VAVIR'
        })
    
    # Usar token en headers
    headers = {'Authorization': f'Bearer {admin_token}'}
    response = requests.get(f"{settings.VAVIR_API_URL}/api/v1/admin/stats", headers=headers)
    # ...
```

---

## 📊 Templates HTML

Todos los templates heredan de `templates/base.html` (debe existir con Bootstrap 5).

### Panel de Control (`panel_control.html`)
**Bloques:**
- Estadísticas en cards (cuentas activas, transacciones, volumen)
- Botones de acceso rápido
- Tabla de transacciones recientes
- Tabla de transacciones fallidas (si existen)

**Assets requeridos:**
- Bootstrap 5.x
- Font Awesome 6.x (iconos)
- jQuery (opcional, para AJAX)

### Gestión de Cuentas (`cuentas.html`)
**Bloques:**
- Botón "Crear Nueva Cuenta"
- Formulario de filtros (cuenta, estado, usuario)
- Tabla de cuentas con acciones (Ver, Editar, Bloquear)

### Crear Cuenta (`crear_cuenta.html`)
**Bloques:**
- Formulario con validación HTML5
- Card informativa con instrucciones
- Mensajes de éxito/error

### Monitor de Transacciones (`monitor.html`)
**Bloques:**
- Toggle de auto-refresh (checkbox fijo en esquina)
- Cards con estadísticas rápidas
- Formulario de filtros colapsable
- Tabla de transacciones con badges de estado
- JavaScript para auto-refresh y funciones AJAX

### Página de Error (`error.html`)
**Bloques:**
- Card con mensaje de error (principal)
- Detalles técnicos (colapsable con `<details>`)
- Código de error y timestamp
- Botones de acción (Volver al panel, Ver estado del sistema)
- Card de soporte con información de contacto

---

## 🔒 Seguridad y Auditoría

### Protección de Vistas
Todas las vistas admin requieren:
```python
@login_required
@user_passes_test(lambda u: u.is_superuser)
def vista_admin(request):
    # ...
```

**Validaciones automáticas:**
- Usuario debe estar autenticado en Django
- Usuario debe tener `is_superuser=True`
- Sin estas condiciones: redirect a `/admin/login/`

### Logging de Auditoría
Operaciones críticas se registran con `logger.critical()`:

```python
logger.critical(
    f"[VAVIR ADMIN] Cuenta creada por {request.user.username}: "
    f"user_id={user_id}, account={new_account_number}"
)
```

**Operaciones auditadas:**
- Creación de cuentas
- Procesamiento de pagos manuales
- Bloqueo/desbloqueo de cuentas (futuro)
- Cancelación de transacciones (futuro)
- Reintento de transacciones fallidas (futuro)

**Ubicación de logs:**
- Consola (desarrollo)
- Archivo `logs/vavir_admin.log` (producción, si configurado)
- Syslog (opcional con handler configurado)

### Manejo de Errores
Patrón consistente en todas las vistas:

```python
try:
    admin_token = get_admin_token()
    if not admin_token:
        raise ValueError("No se pudo obtener token de autenticación")
    
    # Operaciones API...
    
except requests.exceptions.RequestException as e:
    logger.error(f"Error llamando API VAVIR: {str(e)}")
    return render(request, 'vavir/error.html', {
        'error': 'Error de comunicación con el servicio VAVIR',
        'details': str(e)
    })
except Exception as e:
    logger.error(f"Error en panel admin VAVIR: {str(e)}")
    return render(request, 'vavir/error.html', {
        'error': 'Error interno del servidor',
        'details': str(e)
    })
```

---

## 🚀 Despliegue y Configuración

### 1. Configurar Variables de Entorno

**Django Central:**
```bash
# .env en raíz del proyecto
VAVIR_API_URL=http://vavir:9001
VAVIR_ADMIN_USER=admin_vavir
VAVIR_ADMIN_PASSWORD=<generar con: python -c "import secrets;print(secrets.token_urlsafe(32))">
```

**FastAPI VAVIR:**
```bash
# services/vavir/.env
ADMIN_USERNAME=admin_vavir
ADMIN_PASSWORD_HASH=<generar SHA256 del password de arriba>
VAVIR_JWT_SECRET=<generar con: python -c "import secrets;print(secrets.token_hex(64))">
```

### 2. Generar Password Hash
```python
import hashlib
password = "tu_password_vavir"  # El mismo de Django .env
print(hashlib.sha256(password.encode()).hexdigest())
```

### 3. Aplicar Migraciones (si necesario)
```bash
docker-compose exec app python manage.py migrate
```

### 4. Crear Superusuario
```bash
docker-compose exec app python manage.py createsuperuser
```

### 5. Verificar Servicios
```bash
# Health check VAVIR
curl http://localhost:9001/health

# Health check DB VAVIR
curl http://localhost:9001/health/db

# Test login admin (reemplazar credenciales)
curl -X POST http://localhost:9001/api/v1/auth/admin/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin_vavir", "password": "tu_password"}'
```

### 6. Acceder al Panel
1. Login en Django admin: `https://cocogum.org/admin/` (o localhost:8100)
2. Usuario debe ser superusuario
3. Navegar a: `https://cocogum.org/vavir/admin/panel/`

---

## 🧪 Testing

### Test de Autenticación
```bash
# En Django shell
python manage.py shell

from django.conf import settings
import requests

response = requests.post(
    f"{settings.VAVIR_API_URL}/api/v1/auth/admin/login",
    json={
        "username": settings.VAVIR_ADMIN_USER,
        "password": settings.VAVIR_ADMIN_PASSWORD
    }
)
print(response.json())
# Debe retornar: {"access_token": "...", "token_type": "bearer", "expires_in": 28800}
```

### Test de Endpoints Admin
```bash
# Obtener token primero
TOKEN=$(curl -s -X POST http://localhost:9001/api/v1/auth/admin/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin_vavir", "password": "tu_password"}' | jq -r .access_token)

# Test stats
curl -H "Authorization: Bearer $TOKEN" http://localhost:9001/api/v1/admin/stats | jq

# Test accounts
curl -H "Authorization: Bearer $TOKEN" http://localhost:9001/api/v1/admin/accounts | jq

# Test transacciones recientes
curl -H "Authorization: Bearer $TOKEN" http://localhost:9001/api/v1/admin/transactions/recent?limit=10 | jq
```

---

## 📝 Tareas Pendientes (TODOs)

### Funcionalidad Completa
- [ ] Crear template `procesar_pago.html` (formulario de pagos manuales)
- [ ] Crear template `estado.html` (health check detallado)
- [ ] Implementar funciones AJAX para acciones rápidas:
  - [ ] `viewDetails(txId)` → Modal con detalles completos de transacción
  - [ ] `retryTx(txId)` → Reintentar transacción fallida con AJAX
  - [ ] `blockAccount(accountNumber)` → Bloquear cuenta con confirmación
- [ ] Implementar edición de cuentas (límites, estado)
- [ ] Agregar búsqueda de transacciones por ID
- [ ] Exportar reportes a CSV/Excel

### Seguridad Mejorada
- [ ] Rate limiting en endpoints admin (FastAPI)
- [ ] IP whitelisting para API admin (opcional)
- [ ] Autenticación de dos factores (2FA) para superusuarios (Django)
- [ ] Rotación automática de tokens JWT (refresh tokens)

### Monitoreo
- [ ] Dashboard con gráficos en tiempo real (Chart.js)
- [ ] Alertas por email para transacciones fallidas críticas
- [ ] Integración con Prometheus/Grafana
- [ ] Logs estructurados a ELK stack (Elasticsearch, Logstash, Kibana)

---

## 🆘 Troubleshooting

### Error: "No se pudo autenticar con el servicio VAVIR"
**Causa:** `get_admin_token()` retorna `None`

**Soluciones:**
1. Verificar que VAVIR service esté corriendo: `docker-compose ps vavir`
2. Verificar variables env:
   ```bash
   docker-compose exec app python manage.py shell
   >>> from django.conf import settings
   >>> print(settings.VAVIR_API_URL, settings.VAVIR_ADMIN_USER, settings.VAVIR_ADMIN_PASSWORD)
   ```
3. Verificar conectividad red interna:
   ```bash
   docker-compose exec app curl http://vavir:9001/health
   ```
4. Verificar credenciales FastAPI:
   ```bash
   # En services/vavir/.env
   cat .env | grep ADMIN
   ```

### Error: "401 Unauthorized" al llamar endpoints admin
**Causa:** Token JWT inválido o expirado

**Soluciones:**
1. Verificar secreto JWT coincide entre Django y FastAPI:
   ```bash
   # Django .env: VAVIR_JWT_SECRET
   # services/vavir/.env: VAVIR_JWT_SECRET
   ```
2. Verificar password hash SHA256:
   ```python
   import hashlib
   print(hashlib.sha256(b"tu_password").hexdigest())
   # Debe coincidir con ADMIN_PASSWORD_HASH en services/vavir/.env
   ```
3. Forzar renovación de token (reiniciar vista o esperar expiración 8h)

### Error: "Access denied" al acceder a /vavir/admin/panel/
**Causa:** Usuario no es superusuario

**Soluciones:**
1. Verificar en Django admin: Usuario → marcar "Superuser status"
2. O por shell:
   ```bash
   python manage.py shell
   >>> from django.contrib.auth import get_user_model
   >>> User = get_user_model()
   >>> user = User.objects.get(username='tu_usuario')
   >>> user.is_superuser = True
   >>> user.save()
   ```

### Logs no aparecen en archivo
**Causa:** Handler de archivo no configurado en `settings.py`

**Solución:**
```python
# En central/settings.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'logs' / 'vavir_admin.log',
        },
    },
    'loggers': {
        'vavir': {
            'handlers': ['file'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}
```

---

## 📚 Referencias

- **Arquitectura VAVIR:** `ARQUITECTURA_VAVIR_INDEPENDIENTE.md`
- **Manual Despliegue:** `MANUAL_DESPLIEGUE_VAVIR.md`
- **JWT Service-to-Service:** `ayudas/jwt_service.md`
- **Gestión Secretos:** `ayudas/secrets.md`
- **FastAPI Admin Endpoints:** `services/vavir/app/api/admin.py`
- **Security Manager:** `services/vavir/app/core/security.py`

---

## 📞 Soporte

Para problemas o preguntas sobre el sistema admin VAVIR:
- **Email:** soporte@cocogum.org
- **Documentación:** `/docs/vavir/`
- **Logs:** `docker-compose logs -f app vavir`
