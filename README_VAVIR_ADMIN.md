# 🎛️ Sistema de Administración VAVIR

Panel de administración web para gestionar el microservicio VAVIR (Valores Virtuales COCOGUM) desde Django Central.

## 🚀 Inicio Rápido

### 1. Configurar Variables de Entorno

Edita `.env` en la raíz del proyecto:

```bash
# Configuración VAVIR Admin
VAVIR_API_URL=http://vavir:9001
VAVIR_ADMIN_USER=admin_vavir
VAVIR_ADMIN_PASSWORD=<generar_password_seguro>
```

**Generar password seguro:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 2. Configurar FastAPI VAVIR

Edita `services/vavir/.env`:

```bash
ADMIN_USERNAME=admin_vavir
ADMIN_PASSWORD_HASH=<hash_sha256_del_password>
VAVIR_JWT_SECRET=<generar_secret_128_hex>
```

**Generar hash del password:**
```python
import hashlib
password = "tu_password_del_paso_1"
print(hashlib.sha256(password.encode()).hexdigest())
```

**Generar JWT secret:**
```bash
python -c "import secrets; print(secrets.token_hex(64))"
```

### 3. Levantar Servicios

```bash
# Levantar stack completo
docker-compose up -d

# Crear superusuario (si aún no existe)
docker-compose exec app python manage.py createsuperuser
```

### 4. Verificar Instalación

```bash
# Ejecutar script de verificación
./test_vavir_admin.sh
```

### 5. Acceder al Panel

**URL:** http://localhost:8100/vavir/admin/panel/  
**Requiere:** Usuario Django con `is_superuser=True`

---

## 📋 Funcionalidades

### Panel de Control
- Dashboard con estadísticas del sistema VAVIR
- Resumen de transacciones recientes
- Alertas de transacciones fallidas
- Accesos rápidos a todas las secciones

### Gestión de Cuentas
- Listar todas las cuentas VAVIR
- Filtros por estado, usuario, número de cuenta
- Crear nuevas cuentas con límites personalizados
- Ver detalles y historial de transacciones

### Procesamiento de Pagos
- Procesar pagos manuales entre cuentas
- Formulario con validaciones completas
- Auditoría automática de operaciones
- Confirmación y resumen antes de ejecutar

### Monitor de Transacciones
- Vista en tiempo real de transacciones
- Auto-refresh configurable (30 segundos)
- Filtros avanzados (estado, tipo, cuenta, monto)
- Estadísticas dinámicas (completadas, pendientes, fallidas)

### Estado del Sistema
- Health check detallado de VAVIR
- Estado de base de datos y procesamiento
- Métricas de rendimiento
- Verificación de servicios dependientes

---

## 🔐 Seguridad

### Backend-Only Authentication

Las credenciales de administrador **NUNCA** se exponen en el navegador:

1. Usuario accede con su cuenta Django (superuser)
2. Django backend usa credenciales de `.env` para autenticarse con FastAPI
3. FastAPI retorna token JWT temporal (8 horas)
4. Django usa el token para todas las llamadas API
5. Usuario solo ve resultados renderizados en HTML

### Protección de Vistas

Todas las vistas admin requieren:
- `@login_required` - Usuario autenticado en Django
- `@user_passes_test(is_superuser)` - Usuario debe ser superadministrador

### Auditoría

Operaciones críticas se registran automáticamente:
- Creación de cuentas
- Procesamiento de pagos manuales
- Cancelación de transacciones
- Cambios en estados de cuenta

**Logs:** `logger.critical()` con username, timestamp, detalles de operación

---

## 🛠️ Troubleshooting

### Error: "No se pudo autenticar con el servicio VAVIR"

**Causas posibles:**
1. VAVIR service no está corriendo
2. Variables `VAVIR_ADMIN_USER` o `VAVIR_ADMIN_PASSWORD` no configuradas
3. Password hash incorrecto en `services/vavir/.env`

**Solución:**
```bash
# Verificar servicios
docker-compose ps vavir

# Verificar variables Django
docker-compose exec app python manage.py shell
>>> from django.conf import settings
>>> print(settings.VAVIR_ADMIN_USER, settings.VAVIR_ADMIN_PASSWORD)

# Verificar conectividad
docker-compose exec app curl http://vavir:9001/health
```

### Error: "Access denied" al acceder al panel

**Causa:** Usuario no es superusuario

**Solución:**
```bash
# Marcar usuario como superusuario
docker-compose exec app python manage.py shell
>>> from django.contrib.auth import get_user_model
>>> User = get_user_model()
>>> user = User.objects.get(username='tu_usuario')
>>> user.is_superuser = True
>>> user.save()
```

### Error: "401 Unauthorized" en llamadas API

**Causa:** Token JWT inválido o expirado

**Solución:**
- Verificar que `VAVIR_JWT_SECRET` sea el mismo en Django y FastAPI
- Verificar hash SHA256 del password coincide
- Reiniciar vista para renovar token (expiración 8h)

---

## 📚 Documentación Completa

- **Guía de Administración:** `docs/VAVIR_ADMIN_GUIDE.md` (50+ páginas)
- **Resumen de Implementación:** `docs/VAVIR_ADMIN_IMPLEMENTATION.md`
- **Arquitectura VAVIR:** `ARQUITECTURA_VAVIR_INDEPENDIENTE.md`
- **Manual de Despliegue:** `MANUAL_DESPLIEGUE_VAVIR.md`

---

## 🧪 Testing

```bash
# Script automatizado de verificación
./test_vavir_admin.sh

# Tests manuales
# 1. Health check VAVIR
curl http://localhost:9001/health

# 2. Login admin
curl -X POST http://localhost:9001/api/v1/auth/admin/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin_vavir", "password": "tu_password"}'

# 3. Stats con token
curl -H "Authorization: Bearer <TOKEN>" \
  http://localhost:9001/api/v1/admin/stats
```

---

## 📞 Soporte

**Email:** soporte@cocogum.org  
**Documentación:** `/docs/vavir/`  
**Logs:** `docker-compose logs -f app vavir`

---

## ✅ Checklist de Configuración

- [ ] Variables env configuradas en `.env`
- [ ] Hash SHA256 generado y configurado en `services/vavir/.env`
- [ ] JWT secret configurado (mismo en ambos servicios)
- [ ] Servicios Docker corriendo (`docker-compose ps`)
- [ ] Superusuario creado (`manage.py createsuperuser`)
- [ ] Health checks pasando (`./test_vavir_admin.sh`)
- [ ] Acceso al panel funcionando (`/vavir/admin/panel/`)

---

**Versión:** 1.0.0  
**Última actualización:** 2024-01-XX  
**Estado:** ✅ Producción Ready
