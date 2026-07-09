# 🤖 INSTRUCCIONES PARA IA - IMPLEMENTACIÓN TIENDA VIRTUAL VAVIR

## 📋 RESUMEN PARA AGENTE DE IA EN PORTALES

Estimado agente de IA trabajando en `portal_colombia` u otros portales municipales:

Esta guía te permitirá implementar en **~30 minutos** una tienda virtual completa con pasarela de pagos VAVIR conectada a COCOGUM Central.

---

## 🚀 INICIO RÁPIDO (3 PASOS)

### 1️⃣ Ejecutar Script de Setup Automático

```bash
cd /home/cocogum_central/cocogum_central/
./setup_tienda_portal.sh
```

**El script te pedirá**:
- Nombre del portal (ej: `portal_colombia`)
- Código CEP del municipio (5 dígitos)
- Token de autenticación de COCOGUM Central
- Ruta completa del portal

**El script creará automáticamente**:
- ✅ Estructura de carpetas
- ✅ Archivos de configuración
- ✅ Templates HTML base
- ✅ JavaScript para pasarela VAVIR
- ✅ Variables de entorno (.env)

### 2️⃣ Copiar Código Django

Abre el archivo:
```
/home/cocogum_central/cocogum_central/GUIA_IMPLEMENTACION_TIENDAS_PORTALES.md
```

Copia y pega en tu portal:

**A) `tienda/models.py`** (líneas ~147-300)
- Modelos: `Producto`, `OrdenCompra`, `ItemOrden`, `AcreditacionEmpresa`

**B) `tienda/views.py`** (líneas ~305-585)
- Vistas: catálogo, checkout, procesamiento VAVIR, acreditación

**C) `tienda/urls.py`** (líneas ~590-610)
- Rutas URL de la tienda

**D) `tienda/admin.py`** (líneas ~615-695)
- Admin de Django para gestión

### 3️⃣ Configurar e Integrar

```bash
# En tu portal (ej: portal_colombia/)

# 1. Agregar app a settings.py
# En INSTALLED_APPS agregar:
'tienda.apps.TiendaConfig',

# 2. Agregar URLs en config/urls.py
from django.urls import path, include
urlpatterns = [
    # ... tus URLs existentes
    path('tienda/', include('tienda.urls')),
]

# 3. Ejecutar migraciones
python manage.py makemigrations tienda
python manage.py migrate

# 4. Crear superusuario (si no existe)
python manage.py createsuperuser

# 5. Cargar archivos estáticos
python manage.py collectstatic --noinput

# 6. Iniciar servidor de desarrollo
python manage.py runserver
```

---

## 🔧 CONFIGURACIÓN NECESARIA

### Variables de Entorno (ya creadas por el script)

El script ya agregó a tu `.env`:

```bash
COCOGUM_CENTRAL_URL=https://central.cocogum.org
COCOGUM_AUTH_TOKEN=<tu-token>
PORTAL_CEP_CODE=<tu-cep>
PORTAL_NAME=<tu-portal>
VAVIR_ENABLED=True
```

### Settings de Django (agregar manualmente)

En `config/settings.py` de tu portal, agregar al final:

```python
# Configuración COCOGUM Central
COCOGUM_CENTRAL_URL = os.getenv('COCOGUM_CENTRAL_URL', 'https://central.cocogum.org')
COCOGUM_AUTH_TOKEN = os.getenv('COCOGUM_AUTH_TOKEN', '')
PORTAL_CEP_CODE = os.getenv('PORTAL_CEP_CODE', '12345')

# Configuración VAVIR
VAVIR_ENABLED = True
VAVIR_COMMISSION_RATE = 0.025
VAVIR_MIN_TRANSACTION = 1000
VAVIR_MAX_TRANSACTION = 50000000

# Tienda virtual
STORE_MAX_PRODUCTS = 15
STORE_PRODUCT_GRID = '3x5'
STORE_MAX_IMAGE_SIZE_MB = 5
STORE_ALLOWED_IMAGE_TYPES = ['jpg', 'jpeg', 'png', 'webp']

# Acreditación empresarial
ACCREDITATION_ENABLED = True
ACCREDITATION_MAX_FILE_SIZE_MB = 10
ACCREDITATION_REVIEW_PERIOD_DAYS = 15
```

---

## 🧪 TESTING RÁPIDO

### Test 1: Verificar Conectividad

```bash
curl -X POST https://central.cocogum.org/api/internal/ping/ \
  -H "X-Auth-Token: TU_TOKEN_AQUI" \
  -H "X-Request-Source: portal-colombia"

# Respuesta esperada: HTTP 200
```

### Test 2: Verificar Instalación

```bash
# En tu portal
python manage.py test tienda

# O usa el validador HTML
# Abre: http://localhost:8000/tienda/validador-instalacion.html
```

### Test 3: Cargar Producto de Prueba

```bash
# Acceder al admin
http://localhost:8000/admin/

# Ir a: Tienda Virtual VAVIR > Productos > Agregar producto

# Crear un producto de prueba:
- Nombre: "Producto Test"
- Precio: 10000 VAVIR
- Stock: 100
- Municipio CEP: [tu código CEP]
- Activo: ✓
```

### Test 4: Probar Compra Completa

1. Ir a: `http://localhost:8000/tienda/`
2. Agregar producto al carrito
3. Proceder al checkout
4. Ingresar número de afiliado válido (formato: `12345-67890-123`)
5. Confirmar pago
6. Verificar que la transacción se procesa correctamente

---

## 📊 ENDPOINTS DE API DISPONIBLES

Ya implementados en el código que copiarás:

### Para Frontend (JavaScript):

```javascript
// Verificar afiliado
POST /tienda/api/afiliado/verificar/
Body: {"numero_afiliado": "12345-67890-123"}

// Procesar pago
POST /tienda/api/pago/procesar/
Body: {
  "numero_afiliado": "12345-67890-123",
  "items": [
    {"producto_id": 1, "cantidad": 2},
    {"producto_id": 3, "cantidad": 1}
  ]
}

// Acreditación empresarial
POST /tienda/api/acreditacion/procesar/
FormData con: nombre_empresa, tipo_empresa, nit, archivos...
```

### Para COCOGUM Central:

Los endpoints que tu código usará (ya implementados en las vistas):

```
POST /api/internal/ping/                       # Verificar conectividad
POST /api/internal/validation/cross-check/     # Validar afiliado + CEP
POST /api/internal/vavir/process/              # Procesar transacción VAVIR
GET  /api/internal/affiliate/{numero}/verify/  # Verificar afiliado
```

---

## 🎯 FUNCIONALIDADES INCLUIDAS

### ✅ Tienda Virtual:
- Catálogo de hasta 15 productos
- Grid 3x5 responsive
- Carrito de compras dinámico
- Subida de imágenes de productos
- Control de inventario
- Categorización de productos

### ✅ Pasarela VAVIR:
- Procesamiento en tiempo real
- Validación cruzada con código CEP
- Verificación de afiliado
- Tokens de autorización
- Auditoría completa de transacciones

### ✅ Sistema de Acreditación:
- Formulario empresarial completo
- Soporte para EFAM, EMIL, EMPRODEM
- Subida de documentos requeridos
- Workflow de revisión y aprobación
- Notificaciones por email

### ✅ Admin Dashboard:
- Gestión de productos
- Historial de órdenes
- Acreditaciones pendientes
- Métricas de ventas
- Top productos más vendidos

---

## 🔐 SEGURIDAD IMPLEMENTADA

El código incluye:

- ✅ Validación de tokens en todas las peticiones
- ✅ Verificación de código CEP
- ✅ CSRF protection
- ✅ SQL injection prevention (Django ORM)
- ✅ Rate limiting (configurable)
- ✅ Logging de auditoría
- ✅ Headers de seguridad
- ✅ Timeouts en requests externos

---

## 📁 ESTRUCTURA FINAL

Después de ejecutar todo:

```
portal_colombia/
├── tienda/                          # App Django
│   ├── __init__.py
│   ├── apps.py
│   ├── models.py                    # ← Copiar de guía
│   ├── views.py                     # ← Copiar de guía
│   ├── urls.py                      # ← Copiar de guía
│   ├── admin.py                     # ← Copiar de guía
│   ├── migrations/
│   └── tests/
├── templates/
│   ├── tienda/
│   │   ├── index.html              # ← Generado por script
│   │   ├── producto.html
│   │   ├── carrito.html
│   │   └── checkout.html
│   └── acreditacion/
│       └── formulario-empresa.html  # ← Generado por script
├── static/
│   └── tienda/
│       ├── css/
│       └── js/
│           ├── vavir-gateway.js     # ← Generado por script
│           └── business-accreditation-api.js
├── media/
│   ├── productos/
│   └── acreditacion/
├── config/
│   ├── settings.py                  # ← Modificar manualmente
│   ├── urls.py                      # ← Modificar manualmente
│   └── vavir-config.json           # ← Generado por script
└── .env                             # ← Generado por script
```

---

## 🆘 TROUBLESHOOTING COMÚN

### ❌ Error: "Token inválido"
**Solución**: Solicitar nuevo token a COCOGUM Central
```bash
# Contactar: soporte@cocogum.org
```

### ❌ Error: "CEP code mismatch"
**Solución**: Verificar que el código CEP en `.env` coincida con el del afiliado
```python
# El CEP se extrae del número de afiliado
# Formato: [CEP]-[ID]-[CHECK]
# Ejemplo: 12345-67890-123
#          ^^^^^
#          Este es el CEP
```

### ❌ Error: "Connection timeout"
**Solución**: Verificar conectividad con COCOGUM Central
```bash
ping central.cocogum.org
curl -I https://central.cocogum.org
```

### ❌ Error: "Migraciones fallan"
**Solución**: Verificar que los modelos estén correctamente copiados
```bash
python manage.py makemigrations --dry-run
python manage.py migrate --fake-initial
```

---

## 📞 SOPORTE

### Antes de preguntar, verifica:
1. ✅ Script ejecutado sin errores
2. ✅ Código copiado completo desde la guía
3. ✅ Variables de entorno configuradas
4. ✅ Token válido y activo
5. ✅ Migraciones ejecutadas
6. ✅ Test de conectividad exitoso

### Contacto COCOGUM Central:
- **Email**: soporte@cocogum.org
- **Teléfono**: +57 1 234-5678
- **Documentación**: `/home/cocogum_central/cocogum_central/ayudas/`

---

## ✅ CHECKLIST FINAL

Antes de considerar completada la implementación:

- [ ] Script `setup_tienda_portal.sh` ejecutado sin errores
- [ ] Código de `models.py` copiado y funcionando
- [ ] Código de `views.py` copiado y funcionando
- [ ] Código de `urls.py` copiado e integrado
- [ ] Código de `admin.py` copiado y funcionando
- [ ] Variables agregadas a `settings.py`
- [ ] URLs agregadas a `config/urls.py`
- [ ] Migraciones ejecutadas: `python manage.py migrate`
- [ ] Test de conectividad exitoso (HTTP 200)
- [ ] Producto de prueba creado en admin
- [ ] Compra de prueba completada exitosamente
- [ ] Acreditación empresarial accesible
- [ ] Logs sin errores críticos

---

## 🎉 RESULTADO FINAL

Cuando termines, tendrás:

1. ✅ **Tienda virtual funcional** en `http://tu-portal/tienda/`
2. ✅ **Admin completo** en `http://tu-portal/admin/tienda/`
3. ✅ **Pasarela VAVIR** integrada con validación CEP
4. ✅ **Sistema de acreditación** en `http://tu-portal/tienda/acreditacion/`
5. ✅ **API endpoints** para frontend
6. ✅ **Auditoría completa** de transacciones
7. ✅ **Dashboard de métricas** para administradores

---

**¡Éxito en tu implementación! 🚀**

*Si encuentras algún problema, consulta `GUIA_IMPLEMENTACION_TIENDAS_PORTALES.md` para detalles técnicos completos.*
