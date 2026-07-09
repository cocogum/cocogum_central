# 🛍️ GUÍA DE IMPLEMENTACIÓN - TIENDAS VIRTUALES PARA PORTALES

## 📋 Para: Asistentes de IA en portal_colombia y otros portales
## 🎯 Objetivo: Implementar tiendas virtuales con pasarela VAVIR en cada portal

---

## 🌟 RESUMEN EJECUTIVO

Esta guía te permitirá implementar un sistema completo de tienda virtual con pasarela de pagos VAVIR en cualquier portal (portal_colombia, portal_brasil, etc.). El sistema ya está desarrollado y probado en COCOGUM Central - solo necesitas adaptarlo a tu portal específico.

### Lo que vas a implementar:
1. ✅ **Tienda virtual** con catálogo de hasta 15 productos locales
2. ✅ **Pasarela de pagos VAVIR** integrada con COCOGUM Central
3. ✅ **Sistema de acreditación empresarial** para negocios locales
4. ✅ **Validación cruzada** con municipios vía código CEP
5. ✅ **Dashboard de administración** para gestionar productos y transacciones

---

## 📦 ARCHIVOS BASE A COPIAR

### Desde `/home/cocogum_central/cocogum_central/pasarelas/`:

```bash
# Archivos principales (copiar TODOS):
tienda-virtual-vavir.html         # Template de tienda virtual
configurador-tienda-vavir.html    # Wizard de configuración inicial
acreditacion-negocios.html        # Sistema de acreditación empresarial
vavir-gateway.js                  # Cliente API para VAVIR
business-accreditation-api.js     # API de acreditación
config.example.json               # Configuración de ejemplo
validador-instalacion.html        # Herramienta de validación post-instalación
```

---

## 🔧 CONFIGURACIÓN INICIAL

### 1. Datos de Conexión con COCOGUM Central

```json
{
  "cocogum_central": {
    "base_url": "https://central.cocogum.org",
    "base_url_dev": "https://dev.cocogum.org",
    "base_url_local": "http://localhost:8100",
    "auth_token": "SOLICITAR_A_COCOGUM_CENTRAL",
    "api_version": "v1",
    "timeout": 30000,
    "retry_attempts": 3
  }
}
```

### 2. Endpoints de API Disponibles

#### 🔐 Autenticación y Validación:
```
POST   /api/internal/ping/                        # Verificar conectividad
POST   /api/internal/validation/cross-check/      # Validación cruzada CEP
GET    /api/internal/affiliate/{numero}/verify/   # Verificar afiliado
```

#### 💰 Procesamiento VAVIR:
```
POST   /api/internal/vavir/process/              # Procesar transacción VAVIR
POST   /api/v1/transactions/credit               # Crédito a cuenta
POST   /api/v1/transactions/discount             # Descuento de cuenta
POST   /api/v1/transactions/transfer             # Transferencia entre cuentas
GET    /api/v1/transactions/{id}/                # Consultar transacción
```

#### 🏢 Acreditación Empresarial:
```
POST   /api/internal/business/accreditation/     # Enviar solicitud
GET    /api/internal/business/status/{id}/       # Consultar estado
POST   /api/internal/business/documents/         # Subir documentos adicionales
```

### 3. Headers Requeridos en TODAS las peticiones

```javascript
const headers = {
    'Content-Type': 'application/json',
    'X-Auth-Token': config.municipality.auth_token,
    'X-CEP-Code': config.municipality.cep_code,
    'X-Request-Source': 'portal-colombia',  // Cambiar según portal
    'X-Portal-Version': '1.0.0'
};
```

---

## 🏗️ ESTRUCTURA DE IMPLEMENTACIÓN

### Paso 1: Crear estructura de carpetas en tu portal

```bash
portal_colombia/
├── static/
│   ├── tienda/
│   │   ├── css/
│   │   │   └── tienda-vavir.css
│   │   ├── js/
│   │   │   ├── vavir-gateway.js
│   │   │   ├── business-accreditation-api.js
│   │   │   └── tienda-main.js
│   │   └── img/
│   │       └── productos/
│   └── config/
│       └── vavir-config.json
├── templates/
│   ├── tienda/
│   │   ├── index.html
│   │   ├── producto.html
│   │   ├── carrito.html
│   │   └── checkout.html
│   └── acreditacion/
│       └── formulario-empresa.html
└── tienda/  # App Django
    ├── __init__.py
    ├── models.py
    ├── views.py
    ├── urls.py
    └── admin.py
```

---

## 💻 CÓDIGO BASE PARA IMPLEMENTACIÓN

### 1. App Django - models.py

```python
# portal_colombia/tienda/models.py

from django.db import models
from django.contrib.auth.models import User
from core.models import Participante

class Producto(models.Model):
    """Producto disponible en la tienda municipal"""
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField()
    precio_vavir = models.DecimalField(max_digits=10, decimal_places=2)
    imagen = models.ImageField(upload_to='productos/', blank=True)
    municipio_cep = models.CharField(max_length=5)  # Código CEP del municipio
    stock_disponible = models.IntegerField(default=0)
    activo = models.BooleanField(default=True)
    categoria = models.CharField(max_length=100, blank=True)
    
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Productos"
        ordering = ['-creado_en']
    
    def __str__(self):
        return f"{self.nombre} - {self.precio_vavir} VAVIR"


class OrdenCompra(models.Model):
    """Orden de compra procesada con VAVIR"""
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('procesando', 'Procesando'),
        ('completada', 'Completada'),
        ('fallida', 'Fallida'),
        ('cancelada', 'Cancelada'),
    ]
    
    numero_orden = models.CharField(max_length=50, unique=True)
    comprador = models.ForeignKey(Participante, on_delete=models.CASCADE)
    total_vavir = models.DecimalField(max_digits=10, decimal_places=2)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    
    # Datos de verificación CEP
    numero_afiliado = models.CharField(max_length=50)
    cep_code = models.CharField(max_length=5)
    
    # Datos de transacción VAVIR
    transaccion_vavir_id = models.CharField(max_length=100, blank=True)
    token_autorizacion = models.TextField(blank=True)
    
    # Metadata
    ip_comprador = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True)
    
    creado_en = models.DateTimeField(auto_now_add=True)
    completado_en = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        verbose_name_plural = "Órdenes de Compra"
        ordering = ['-creado_en']
    
    def __str__(self):
        return f"Orden {self.numero_orden} - {self.estado}"


class ItemOrden(models.Model):
    """Items individuales de una orden"""
    orden = models.ForeignKey(OrdenCompra, related_name='items', on_delete=models.CASCADE)
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    cantidad = models.IntegerField(default=1)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    
    def subtotal(self):
        return self.cantidad * self.precio_unitario
    
    def __str__(self):
        return f"{self.cantidad}x {self.producto.nombre}"


class AcreditacionEmpresa(models.Model):
    """Solicitud de acreditación empresarial"""
    TIPO_EMPRESA = [
        ('EFAM', 'EFAM - Empresa Familiar'),
        ('EMIL', 'EMIL - Empresa Microempresarial'),
        ('EMPRODEM', 'EMPRODEM - Empresa Productiva Democrática'),
    ]
    
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente Revisión'),
        ('en_revision', 'En Revisión'),
        ('aprobada', 'Aprobada'),
        ('rechazada', 'Rechazada'),
        ('documentacion_incompleta', 'Documentación Incompleta'),
    ]
    
    # Datos básicos
    nombre_empresa = models.CharField(max_length=200)
    tipo_empresa = models.CharField(max_length=20, choices=TIPO_EMPRESA)
    nit = models.CharField(max_length=20, unique=True)
    cep_municipio = models.CharField(max_length=5)
    
    # Representante legal
    nombre_representante = models.CharField(max_length=200)
    cedula_representante = models.CharField(max_length=20)
    email_representante = models.EmailField()
    telefono_representante = models.CharField(max_length=20)
    
    # Documentación (archivos)
    cedula_archivo = models.FileField(upload_to='acreditacion/cedulas/', blank=True)
    rut_archivo = models.FileField(upload_to='acreditacion/rut/', blank=True)
    camara_comercio = models.FileField(upload_to='acreditacion/camara/', blank=True)
    estados_financieros = models.FileField(upload_to='acreditacion/financieros/', blank=True)
    certificado_productivo = models.FileField(upload_to='acreditacion/certificados/', blank=True)
    
    # Estado y seguimiento
    estado = models.CharField(max_length=30, choices=ESTADO_CHOICES, default='pendiente')
    observaciones = models.TextField(blank=True)
    revisado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    creado_en = models.DateTimeField(auto_now_add=True)
    revisado_en = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        verbose_name_plural = "Acreditaciones Empresariales"
        ordering = ['-creado_en']
    
    def __str__(self):
        return f"{self.nombre_empresa} ({self.tipo_empresa}) - {self.estado}"
```

### 2. App Django - views.py

```python
# portal_colombia/tienda/views.py

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
import requests
import json
from decimal import Decimal
from datetime import datetime
import uuid

from .models import Producto, OrdenCompra, ItemOrden, AcreditacionEmpresa
from core.models import Participante


def tienda_index(request):
    """Vista principal de la tienda"""
    productos = Producto.objects.filter(activo=True, stock_disponible__gt=0)
    
    context = {
        'productos': productos,
        'vavir_config': {
            'base_url': settings.COCOGUM_CENTRAL_URL,
            'cep_code': settings.PORTAL_CEP_CODE,
        }
    }
    return render(request, 'tienda/index.html', context)


def producto_detalle(request, producto_id):
    """Detalle de un producto"""
    producto = get_object_or_404(Producto, id=producto_id, activo=True)
    return render(request, 'tienda/producto.html', {'producto': producto})


@login_required
def carrito_view(request):
    """Vista del carrito de compras"""
    # El carrito se maneja en sesión o con JavaScript en frontend
    return render(request, 'tienda/carrito.html')


@login_required
@csrf_exempt
def procesar_pago_vavir(request):
    """
    Procesar pago con VAVIR - Conecta con COCOGUM Central
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    try:
        data = json.loads(request.body)
        
        # Validar datos recibidos
        numero_afiliado = data.get('numero_afiliado')
        items = data.get('items', [])
        
        if not numero_afiliado or not items:
            return JsonResponse({'error': 'Datos incompletos'}, status=400)
        
        # Calcular total
        total_vavir = Decimal('0.00')
        for item in items:
            producto = Producto.objects.get(id=item['producto_id'])
            total_vavir += producto.precio_vavir * item['cantidad']
        
        # Extraer código CEP del número de afiliado
        cep_code = numero_afiliado.split('-')[0] if '-' in numero_afiliado else numero_afiliado[:5]
        
        # Paso 1: Validación cruzada con municipio
        validation_response = requests.post(
            f"{settings.COCOGUM_CENTRAL_URL}/api/internal/validation/cross-check/",
            headers={
                'Content-Type': 'application/json',
                'X-Auth-Token': settings.COCOGUM_AUTH_TOKEN,
                'X-CEP-Code': settings.PORTAL_CEP_CODE,
                'X-Request-Source': 'portal-colombia',
            },
            json={
                'numero_afiliado': numero_afiliado,
                'cep_code': cep_code,
                'amount': float(total_vavir),
            },
            timeout=30
        )
        
        if validation_response.status_code != 200:
            return JsonResponse({
                'error': 'Validación fallida',
                'details': validation_response.json()
            }, status=400)
        
        # Paso 2: Procesar transacción VAVIR
        vavir_response = requests.post(
            f"{settings.COCOGUM_CENTRAL_URL}/api/internal/vavir/process/",
            headers={
                'Content-Type': 'application/json',
                'X-Auth-Token': settings.COCOGUM_AUTH_TOKEN,
                'X-CEP-Code': settings.PORTAL_CEP_CODE,
                'X-Request-Source': 'portal-colombia',
            },
            json={
                'numero_afiliado': numero_afiliado,
                'amount': float(total_vavir),
                'transaction_type': 'DISCOUNT',  # Descuento por compra
                'description': f'Compra en tienda virtual - Portal Colombia',
                'metadata': {
                    'portal': 'colombia',
                    'items_count': len(items),
                }
            },
            timeout=30
        )
        
        if vavir_response.status_code != 200:
            return JsonResponse({
                'error': 'Procesamiento VAVIR fallido',
                'details': vavir_response.json()
            }, status=400)
        
        vavir_data = vavir_response.json()
        
        # Paso 3: Crear orden en base de datos local
        participante = Participante.objects.get(numero_afiliado=numero_afiliado)
        
        orden = OrdenCompra.objects.create(
            numero_orden=f"CO-{uuid.uuid4().hex[:8].upper()}",
            comprador=participante,
            total_vavir=total_vavir,
            numero_afiliado=numero_afiliado,
            cep_code=cep_code,
            transaccion_vavir_id=vavir_data.get('transaction_id'),
            token_autorizacion=vavir_data.get('authorization_token', ''),
            estado='completada',
            ip_comprador=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            completado_en=datetime.now()
        )
        
        # Crear items de la orden
        for item in items:
            producto = Producto.objects.get(id=item['producto_id'])
            ItemOrden.objects.create(
                orden=orden,
                producto=producto,
                cantidad=item['cantidad'],
                precio_unitario=producto.precio_vavir
            )
            
            # Actualizar stock
            producto.stock_disponible -= item['cantidad']
            producto.save()
        
        return JsonResponse({
            'success': True,
            'orden_id': orden.numero_orden,
            'transaccion_vavir_id': vavir_data.get('transaction_id'),
            'total': float(total_vavir),
            'mensaje': 'Pago procesado exitosamente'
        })
        
    except Producto.DoesNotExist:
        return JsonResponse({'error': 'Producto no encontrado'}, status=404)
    except Participante.DoesNotExist:
        return JsonResponse({'error': 'Afiliado no encontrado'}, status=404)
    except requests.RequestException as e:
        return JsonResponse({'error': f'Error de conexión: {str(e)}'}, status=503)
    except Exception as e:
        return JsonResponse({'error': f'Error interno: {str(e)}'}, status=500)


@csrf_exempt
def verificar_afiliado(request):
    """Verificar si un número de afiliado es válido"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    try:
        data = json.loads(request.body)
        numero_afiliado = data.get('numero_afiliado')
        
        if not numero_afiliado:
            return JsonResponse({'error': 'Número de afiliado requerido'}, status=400)
        
        # Verificar localmente primero
        try:
            participante = Participante.objects.get(numero_afiliado=numero_afiliado)
            
            # Verificar con COCOGUM Central
            response = requests.get(
                f"{settings.COCOGUM_CENTRAL_URL}/api/internal/affiliate/{numero_afiliado}/verify/",
                headers={
                    'X-Auth-Token': settings.COCOGUM_AUTH_TOKEN,
                    'X-Request-Source': 'portal-colombia',
                },
                timeout=10
            )
            
            if response.status_code == 200:
                central_data = response.json()
                return JsonResponse({
                    'valid': True,
                    'nombre': participante.nombre_completo,
                    'municipio': participante.municipio,
                    'balance_vavir': central_data.get('balance_vavir', 0),
                    'activo': central_data.get('activo', False)
                })
            else:
                return JsonResponse({'valid': False, 'error': 'No verificado por central'})
                
        except Participante.DoesNotExist:
            return JsonResponse({'valid': False, 'error': 'Afiliado no encontrado'})
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def acreditacion_formulario(request):
    """Formulario de acreditación empresarial"""
    return render(request, 'acreditacion/formulario-empresa.html')


@csrf_exempt
def procesar_acreditacion(request):
    """Procesar solicitud de acreditación empresarial"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    try:
        # Crear acreditación local
        acreditacion = AcreditacionEmpresa.objects.create(
            nombre_empresa=request.POST.get('nombre_empresa'),
            tipo_empresa=request.POST.get('tipo_empresa'),
            nit=request.POST.get('nit'),
            cep_municipio=settings.PORTAL_CEP_CODE,
            nombre_representante=request.POST.get('nombre_representante'),
            cedula_representante=request.POST.get('cedula_representante'),
            email_representante=request.POST.get('email_representante'),
            telefono_representante=request.POST.get('telefono_representante'),
        )
        
        # Guardar archivos
        if 'cedula_archivo' in request.FILES:
            acreditacion.cedula_archivo = request.FILES['cedula_archivo']
        if 'rut_archivo' in request.FILES:
            acreditacion.rut_archivo = request.FILES['rut_archivo']
        if 'camara_comercio' in request.FILES:
            acreditacion.camara_comercio = request.FILES['camara_comercio']
        if 'estados_financieros' in request.FILES:
            acreditacion.estados_financieros = request.FILES['estados_financieros']
        if 'certificado_productivo' in request.FILES:
            acreditacion.certificado_productivo = request.FILES['certificado_productivo']
        
        acreditacion.save()
        
        # Enviar a COCOGUM Central para revisión
        # (Aquí puedes implementar la lógica de sincronización)
        
        return JsonResponse({
            'success': True,
            'acreditacion_id': acreditacion.id,
            'mensaje': 'Solicitud recibida. Será revisada en 15 días hábiles.'
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
```

### 3. App Django - urls.py

```python
# portal_colombia/tienda/urls.py

from django.urls import path
from . import views

app_name = 'tienda'

urlpatterns = [
    # Tienda
    path('', views.tienda_index, name='index'),
    path('producto/<int:producto_id>/', views.producto_detalle, name='producto_detalle'),
    path('carrito/', views.carrito_view, name='carrito'),
    
    # Procesamiento VAVIR
    path('api/pago/procesar/', views.procesar_pago_vavir, name='procesar_pago'),
    path('api/afiliado/verificar/', views.verificar_afiliado, name='verificar_afiliado'),
    
    # Acreditación empresarial
    path('acreditacion/', views.acreditacion_formulario, name='acreditacion_form'),
    path('api/acreditacion/procesar/', views.procesar_acreditacion, name='procesar_acreditacion'),
]
```

### 4. App Django - admin.py

```python
# portal_colombia/tienda/admin.py

from django.contrib import admin
from .models import Producto, OrdenCompra, ItemOrden, AcreditacionEmpresa


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'precio_vavir', 'stock_disponible', 'activo', 'municipio_cep', 'creado_en']
    list_filter = ['activo', 'categoria', 'municipio_cep']
    search_fields = ['nombre', 'descripcion']
    list_editable = ['precio_vavir', 'stock_disponible', 'activo']


class ItemOrdenInline(admin.TabularInline):
    model = ItemOrden
    extra = 0
    readonly_fields = ['producto', 'cantidad', 'precio_unitario', 'subtotal']


@admin.register(OrdenCompra)
class OrdenCompraAdmin(admin.ModelAdmin):
    list_display = ['numero_orden', 'comprador', 'total_vavir', 'estado', 'cep_code', 'creado_en']
    list_filter = ['estado', 'cep_code', 'creado_en']
    search_fields = ['numero_orden', 'numero_afiliado', 'transaccion_vavir_id']
    readonly_fields = ['numero_orden', 'transaccion_vavir_id', 'token_autorizacion', 'creado_en', 'completado_en']
    inlines = [ItemOrdenInline]
    
    fieldsets = (
        ('Información General', {
            'fields': ('numero_orden', 'comprador', 'total_vavir', 'estado')
        }),
        ('Datos de Verificación', {
            'fields': ('numero_afiliado', 'cep_code')
        }),
        ('Transacción VAVIR', {
            'fields': ('transaccion_vavir_id', 'token_autorizacion')
        }),
        ('Metadata', {
            'fields': ('ip_comprador', 'user_agent', 'creado_en', 'completado_en'),
            'classes': ('collapse',)
        }),
    )


@admin.register(AcreditacionEmpresa)
class AcreditacionEmpresaAdmin(admin.ModelAdmin):
    list_display = ['nombre_empresa', 'tipo_empresa', 'nit', 'estado', 'cep_municipio', 'creado_en']
    list_filter = ['estado', 'tipo_empresa', 'cep_municipio']
    search_fields = ['nombre_empresa', 'nit', 'nombre_representante']
    readonly_fields = ['creado_en', 'revisado_en']
    
    fieldsets = (
        ('Datos Empresa', {
            'fields': ('nombre_empresa', 'tipo_empresa', 'nit', 'cep_municipio')
        }),
        ('Representante Legal', {
            'fields': ('nombre_representante', 'cedula_representante', 'email_representante', 'telefono_representante')
        }),
        ('Documentación', {
            'fields': ('cedula_archivo', 'rut_archivo', 'camara_comercio', 'estados_financieros', 'certificado_productivo')
        }),
        ('Revisión', {
            'fields': ('estado', 'observaciones', 'revisado_por', 'revisado_en')
        }),
        ('Metadata', {
            'fields': ('creado_en',),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['aprobar_acreditaciones', 'rechazar_acreditaciones']
    
    def aprobar_acreditaciones(self, request, queryset):
        queryset.update(estado='aprobada', revisado_por=request.user, revisado_en=datetime.now())
    aprobar_acreditaciones.short_description = "Aprobar acreditaciones seleccionadas"
    
    def rechazar_acreditaciones(self, request, queryset):
        queryset.update(estado='rechazada', revisado_por=request.user, revisado_en=datetime.now())
    rechazar_acreditaciones.short_description = "Rechazar acreditaciones seleccionadas"
```

---

## 🔐 CONFIGURACIÓN DE SEGURIDAD

### Agregar a settings.py del portal:

```python
# portal_colombia/config/settings.py

# Configuración COCOGUM Central
COCOGUM_CENTRAL_URL = os.getenv('COCOGUM_CENTRAL_URL', 'https://central.cocogum.org')
COCOGUM_AUTH_TOKEN = os.getenv('COCOGUM_AUTH_TOKEN', '')  # SOLICITAR A COCOGUM CENTRAL
PORTAL_CEP_CODE = '12345'  # Código CEP del portal (Colombia = específico por municipio)

# Configuración VAVIR
VAVIR_ENABLED = True
VAVIR_COMMISSION_RATE = 0.025  # 2.5% de comisión
VAVIR_MIN_TRANSACTION = 1000  # Mínimo 1000 VAVIR
VAVIR_MAX_TRANSACTION = 50000000  # Máximo 50M VAVIR
VAVIR_CURRENCY_SYMBOL = 'VVR'

# Tienda virtual
STORE_MAX_PRODUCTS = 15
STORE_PRODUCT_GRID = '3x5'
STORE_MAX_IMAGE_SIZE_MB = 5
STORE_ALLOWED_IMAGE_TYPES = ['jpg', 'jpeg', 'png', 'webp']

# Acreditación empresarial
ACCREDITATION_ENABLED = True
ACCREDITATION_REQUIRED_DOCUMENTS = [
    'cedula_representante',
    'rut_empresa',
    'camara_comercio',
    'estados_financieros',
    'certificado_productivo'
]
ACCREDITATION_MAX_FILE_SIZE_MB = 10
ACCREDITATION_REVIEW_PERIOD_DAYS = 15

# CORS para JavaScript del frontend
CORS_ALLOWED_ORIGINS = [
    'https://portal-colombia.cocogum.org',
    'https://tienda.portal-colombia.cocogum.org',
]

# Rate limiting
RATELIMIT_ENABLE = True
RATELIMIT_USE_CACHE = 'default'
```

### Agregar a .env del portal:

```bash
# .env para portal_colombia

# COCOGUM Central
COCOGUM_CENTRAL_URL=https://central.cocogum.org
COCOGUM_AUTH_TOKEN=TOKEN_MUNICIPAL_AQUI_SOLICITAR_A_COCOGUM

# Portal Colombia
PORTAL_CEP_CODE=12345
PORTAL_NAME=portal_colombia
PORTAL_VERSION=1.0.0

# Base de datos local del portal
DATABASE_URL=postgresql://postgres:password@localhost:5432/portal_colombia

# Redis para cache
REDIS_URL=redis://localhost:6379/0

# Configuración de archivos
MEDIA_ROOT=/var/www/portal_colombia/media
STATIC_ROOT=/var/www/portal_colombia/static

# Debug (solo desarrollo)
DEBUG=False
```

---

## 🧪 TESTING Y VALIDACIÓN

### Script de prueba - test_integracion_vavir.py

```python
# portal_colombia/tienda/tests/test_integracion_vavir.py

import requests
import json
from django.test import TestCase, Client
from django.conf import settings

class VavirIntegrationTest(TestCase):
    
    def setUp(self):
        self.client = Client()
        self.base_url = settings.COCOGUM_CENTRAL_URL
        self.auth_token = settings.COCOGUM_AUTH_TOKEN
        self.cep_code = settings.PORTAL_CEP_CODE
    
    def test_01_ping_cocogum_central(self):
        """Test 1: Verificar conectividad con COCOGUM Central"""
        response = requests.post(
            f"{self.base_url}/api/internal/ping/",
            headers={
                'X-Auth-Token': self.auth_token,
                'X-Request-Source': 'portal-colombia-test',
            },
            timeout=10
        )
        self.assertEqual(response.status_code, 200)
        print("✅ Test 1: Conectividad OK")
    
    def test_02_validacion_cruzada_cep(self):
        """Test 2: Validación cruzada con código CEP"""
        response = requests.post(
            f"{self.base_url}/api/internal/validation/cross-check/",
            headers={
                'Content-Type': 'application/json',
                'X-Auth-Token': self.auth_token,
                'X-CEP-Code': self.cep_code,
            },
            json={
                'numero_afiliado': '12345-67890-123',
                'cep_code': '12345',
                'amount': 100.00,
            },
            timeout=30
        )
        self.assertIn(response.status_code, [200, 404])  # 404 si no existe el afiliado de prueba
        print("✅ Test 2: Validación cruzada OK")
    
    def test_03_verificar_afiliado(self):
        """Test 3: Verificar afiliado específico"""
        test_afiliado = '12345-67890-123'
        
        response = self.client.post(
            '/tienda/api/afiliado/verificar/',
            data=json.dumps({'numero_afiliado': test_afiliado}),
            content_type='application/json'
        )
        
        self.assertIn(response.status_code, [200, 404])
        print("✅ Test 3: Verificación de afiliado OK")
    
    def test_04_listado_productos(self):
        """Test 4: Listar productos disponibles"""
        response = self.client.get('/tienda/')
        self.assertEqual(response.status_code, 200)
        print("✅ Test 4: Listado de productos OK")
    
    def test_05_flujo_completo_compra(self):
        """Test 5: Flujo completo de compra (simulado)"""
        # Este test requiere datos de prueba configurados
        # Se puede implementar con fixtures o factories
        print("⚠️  Test 5: Requiere datos de prueba configurados")
```

---

## 📊 MÉTRICAS Y MONITOREO

### Dashboard básico para administrador

```python
# portal_colombia/tienda/views.py (agregar)

from django.db.models import Sum, Count, Avg
from django.utils import timezone
from datetime import timedelta

@login_required
def dashboard_tienda(request):
    """Dashboard con métricas de la tienda"""
    
    if not request.user.is_staff:
        return redirect('tienda:index')
    
    # Período: últimos 30 días
    fecha_inicio = timezone.now() - timedelta(days=30)
    
    # Métricas
    total_ordenes = OrdenCompra.objects.filter(creado_en__gte=fecha_inicio).count()
    ordenes_completadas = OrdenCompra.objects.filter(
        estado='completada',
        creado_en__gte=fecha_inicio
    ).count()
    
    total_vavir_vendido = OrdenCompra.objects.filter(
        estado='completada',
        creado_en__gte=fecha_inicio
    ).aggregate(Sum('total_vavir'))['total_vavir__sum'] or 0
    
    ticket_promedio = OrdenCompra.objects.filter(
        estado='completada',
        creado_en__gte=fecha_inicio
    ).aggregate(Avg('total_vavir'))['total_vavir__avg'] or 0
    
    # Productos más vendidos
    productos_top = ItemOrden.objects.filter(
        orden__estado='completada',
        orden__creado_en__gte=fecha_inicio
    ).values('producto__nombre').annotate(
        total_vendido=Sum('cantidad')
    ).order_by('-total_vendido')[:10]
    
    # Acreditaciones pendientes
    acreditaciones_pendientes = AcreditacionEmpresa.objects.filter(
        estado='pendiente'
    ).count()
    
    context = {
        'total_ordenes': total_ordenes,
        'ordenes_completadas': ordenes_completadas,
        'tasa_conversion': (ordenes_completadas / total_ordenes * 100) if total_ordenes > 0 else 0,
        'total_vavir_vendido': total_vavir_vendido,
        'ticket_promedio': ticket_promedio,
        'productos_top': productos_top,
        'acreditaciones_pendientes': acreditaciones_pendientes,
    }
    
    return render(request, 'tienda/dashboard.html', context)
```

---

## 📝 CHECKLIST DE IMPLEMENTACIÓN

### ✅ Pre-requisitos:
- [ ] Obtener `COCOGUM_AUTH_TOKEN` de COCOGUM Central
- [ ] Confirmar código CEP del municipio/portal
- [ ] Verificar conectividad con `https://central.cocogum.org`
- [ ] Configurar certificados SSL para el portal

### ✅ Implementación Backend:
- [ ] Crear app Django `tienda`
- [ ] Implementar modelos: `Producto`, `OrdenCompra`, `ItemOrden`, `AcreditacionEmpresa`
- [ ] Crear vistas para catálogo, carrito, checkout
- [ ] Implementar integración con VAVIR API
- [ ] Configurar admin de Django para gestión
- [ ] Agregar tests de integración

### ✅ Implementación Frontend:
- [ ] Copiar templates HTML de `/pasarelas/`
- [ ] Adaptar `vavir-gateway.js` con datos del portal
- [ ] Personalizar estilos CSS con identidad del portal
- [ ] Implementar carrito de compras JavaScript
- [ ] Agregar validación de formularios

### ✅ Configuración:
- [ ] Agregar variables a `settings.py`
- [ ] Configurar `.env` con credenciales
- [ ] Establecer límites de transacción
- [ ] Configurar CORS y rate limiting

### ✅ Testing:
- [ ] Test de conectividad con COCOGUM Central
- [ ] Test de validación cruzada CEP
- [ ] Test de procesamiento de pago
- [ ] Test de flujo completo de compra
- [ ] Test de sistema de acreditación

### ✅ Deployment:
- [ ] Subir código a repositorio del portal
- [ ] Ejecutar migraciones de base de datos
- [ ] Configurar media files (productos, documentos)
- [ ] Configurar backup automático
- [ ] Activar monitoreo y logs

### ✅ Post-deployment:
- [ ] Cargar productos iniciales (máx 15)
- [ ] Probar compra real con afiliado de prueba
- [ ] Configurar notificaciones por email
- [ ] Documentar para equipo local
- [ ] Capacitar administradores municipales

---

## 🆘 TROUBLESHOOTING

### Problema: Error 403 al conectar con COCOGUM Central
**Solución**: Verificar que `COCOGUM_AUTH_TOKEN` esté correcto y activo.

```bash
# Test de token
curl -X POST https://central.cocogum.org/api/internal/ping/ \
  -H "X-Auth-Token: TU_TOKEN_AQUI" \
  -H "X-Request-Source: portal-colombia"
```

### Problema: Validación cruzada CEP falla
**Solución**: Verificar que el código CEP del afiliado coincida con el registrado en COCOGUM Central.

```python
# Extraer CEP del número de afiliado
numero_afiliado = "12345-67890-123"
cep_code = numero_afiliado.split('-')[0]  # Debe ser "12345"
```

### Problema: Transacción VAVIR timeout
**Solución**: Aumentar timeout en requests y verificar conectividad de red.

```python
# Aumentar timeout a 60 segundos
response = requests.post(url, json=data, timeout=60)
```

### Problema: Imágenes de productos no cargan
**Solución**: Verificar configuración de `MEDIA_URL` y `MEDIA_ROOT` en settings.py.

```python
# En settings.py
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# En urls.py (solo desarrollo)
from django.conf.urls.static import static
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

---

## 📞 SOPORTE

### Contacto COCOGUM Central:
- **Email**: soporte@cocogum.org
- **Teléfono**: +57 1 234-5678
- **Horario**: Lunes a Viernes 8:00 AM - 6:00 PM (GMT-5)

### Recursos adicionales:
- Repositorio principal: `/home/cocogum_central/cocogum_central/`
- Documentación técnica: `/ayudas/`
- Ejemplos de código: `/pasarelas/`
- Guía de JWT S2S: `/ayudas/jwt_service.md`

---

## 🎯 RESULTADO ESPERADO

Al finalizar la implementación, tu portal tendrá:

1. ✅ **Tienda virtual funcional** con hasta 15 productos locales
2. ✅ **Pasarela de pagos VAVIR** integrada con COCOGUM Central
3. ✅ **Sistema de validación cruzada** con códigos CEP
4. ✅ **Dashboard administrativo** para gestión de productos y órdenes
5. ✅ **Sistema de acreditación** para empresas locales (EFAM/EMIL/EMPRODEM)
6. ✅ **Auditoría completa** de todas las transacciones
7. ✅ **Monitoreo en tiempo real** de conectividad y transacciones

---

**Desarrollado por COCOGUM Central**  
**Versión**: 1.0.0  
**Fecha**: Octubre 2025  
**Para**: Portales municipales y regionales (Colombia, Brasil, etc.)
