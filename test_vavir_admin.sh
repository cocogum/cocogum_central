#!/bin/bash
# Script de verificación del sistema de administración VAVIR
# Uso: ./test_vavir_admin.sh

set -e

echo "======================================"
echo "🧪 TEST: Sistema Admin VAVIR"
echo "======================================"
echo ""

# Colores
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Funciones helper
success() {
    echo -e "${GREEN}✅ $1${NC}"
}

error() {
    echo -e "${RED}❌ $1${NC}"
}

warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

info() {
    echo -e "ℹ️  $1"
}

# 1. Verificar servicios Docker
echo "1️⃣  Verificando servicios Docker..."
if docker-compose ps | grep -q "vavir.*Up"; then
    success "Servicio VAVIR está UP"
else
    error "Servicio VAVIR NO está corriendo"
    echo "   Ejecutar: docker-compose up -d vavir"
    exit 1
fi

if docker-compose ps | grep -q "app.*Up"; then
    success "Servicio Django (app) está UP"
else
    error "Servicio Django NO está corriendo"
    echo "   Ejecutar: docker-compose up -d app"
    exit 1
fi

echo ""

# 2. Verificar variables de entorno
echo "2️⃣  Verificando variables de entorno..."

# Django
if docker-compose exec -T app python -c "from django.conf import settings; assert settings.VAVIR_API_URL" 2>/dev/null; then
    success "VAVIR_API_URL configurado en Django"
else
    error "VAVIR_API_URL NO configurado"
    exit 1
fi

if docker-compose exec -T app python -c "from django.conf import settings; assert settings.VAVIR_ADMIN_USER" 2>/dev/null; then
    success "VAVIR_ADMIN_USER configurado en Django"
else
    error "VAVIR_ADMIN_USER NO configurado"
    exit 1
fi

if docker-compose exec -T app python -c "from django.conf import settings; assert settings.VAVIR_ADMIN_PASSWORD" 2>/dev/null; then
    success "VAVIR_ADMIN_PASSWORD configurado en Django"
else
    warning "VAVIR_ADMIN_PASSWORD NO configurado (OK en desarrollo)"
fi

echo ""

# 3. Verificar health check VAVIR
echo "3️⃣  Verificando health check VAVIR..."
if docker-compose exec -T vavir curl -s http://localhost:9001/health | grep -q "healthy"; then
    success "VAVIR health check: OK"
else
    error "VAVIR health check: FAILED"
    exit 1
fi

if docker-compose exec -T vavir curl -s http://localhost:9001/health/db | grep -q "healthy"; then
    success "VAVIR database health check: OK"
else
    error "VAVIR database health check: FAILED"
    exit 1
fi

echo ""

# 4. Verificar autenticación admin
echo "4️⃣  Verificando autenticación admin..."

# Obtener credenciales desde Django
VAVIR_USER=$(docker-compose exec -T app python -c "from django.conf import settings; print(settings.VAVIR_ADMIN_USER)" | tr -d '\r')
VAVIR_PASS=$(docker-compose exec -T app python -c "from django.conf import settings; print(settings.VAVIR_ADMIN_PASSWORD or 'NOT_SET')" | tr -d '\r')

if [ "$VAVIR_PASS" = "NOT_SET" ]; then
    warning "VAVIR_ADMIN_PASSWORD no configurado - saltando test de autenticación"
else
    # Test login
    TOKEN_RESPONSE=$(docker-compose exec -T vavir curl -s -X POST http://localhost:9001/api/v1/auth/admin/login \
        -H "Content-Type: application/json" \
        -d "{\"username\": \"$VAVIR_USER\", \"password\": \"$VAVIR_PASS\"}")
    
    if echo "$TOKEN_RESPONSE" | grep -q "access_token"; then
        success "Login admin exitoso - Token JWT obtenido"
        TOKEN=$(echo "$TOKEN_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")
        info "Token: ${TOKEN:0:20}..."
    else
        error "Login admin FALLÓ"
        echo "   Response: $TOKEN_RESPONSE"
        echo ""
        echo "   Posibles causas:"
        echo "   - Password hash incorrecto en services/vavir/.env"
        echo "   - ADMIN_USERNAME no coincide"
        echo "   - Variables no cargadas correctamente"
        exit 1
    fi
fi

echo ""

# 5. Verificar endpoints admin (si tenemos token)
if [ ! -z "$TOKEN" ]; then
    echo "5️⃣  Verificando endpoints admin..."
    
    # Test /admin/stats
    if docker-compose exec -T vavir curl -s -H "Authorization: Bearer $TOKEN" \
        http://localhost:9001/api/v1/admin/stats | grep -q "accounts"; then
        success "GET /admin/stats: OK"
    else
        error "GET /admin/stats: FAILED"
    fi
    
    # Test /admin/accounts
    if docker-compose exec -T vavir curl -s -H "Authorization: Bearer $TOKEN" \
        http://localhost:9001/api/v1/admin/accounts | grep -q "total"; then
        success "GET /admin/accounts: OK"
    else
        error "GET /admin/accounts: FAILED"
    fi
    
    # Test /admin/transactions/recent
    if docker-compose exec -T vavir curl -s -H "Authorization: Bearer $TOKEN" \
        http://localhost:9001/api/v1/admin/transactions/recent | grep -q "\["; then
        success "GET /admin/transactions/recent: OK"
    else
        error "GET /admin/transactions/recent: FAILED"
    fi
    
    # Test /admin/health/detailed
    if docker-compose exec -T vavir curl -s -H "Authorization: Bearer $TOKEN" \
        http://localhost:9001/api/v1/admin/health/detailed | grep -q "status"; then
        success "GET /admin/health/detailed: OK"
    else
        error "GET /admin/health/detailed: FAILED"
    fi
else
    warning "Saltando tests de endpoints admin (no token disponible)"
fi

echo ""

# 6. Verificar archivos Django
echo "6️⃣  Verificando archivos Django..."

if docker-compose exec -T app test -f /app/vavir/views.py; then
    success "vavir/views.py existe"
else
    error "vavir/views.py NO existe"
    exit 1
fi

if docker-compose exec -T app test -f /app/vavir/urls.py; then
    success "vavir/urls.py existe"
else
    error "vavir/urls.py NO existe"
    exit 1
fi

# Verificar templates
for template in panel_control cuentas crear_cuenta procesar_pago monitor estado error; do
    if docker-compose exec -T app test -f "/app/templates/vavir/${template}.html"; then
        success "templates/vavir/${template}.html existe"
    else
        warning "templates/vavir/${template}.html NO existe"
    fi
done

echo ""

# 7. Verificar imports Python
echo "7️⃣  Verificando imports Python..."

if docker-compose exec -T app python -c "from vavir.views import panel_control, gestionar_cuentas, crear_cuenta, procesar_pago, monitor_transacciones, estado_sistema" 2>/dev/null; then
    success "Imports de vistas: OK"
else
    error "Imports de vistas: FAILED"
    docker-compose exec -T app python -c "from vavir.views import panel_control"
    exit 1
fi

echo ""

# 8. Verificar superusuario existe
echo "8️⃣  Verificando superusuario Django..."

SUPERUSER_COUNT=$(docker-compose exec -T app python manage.py shell -c "from django.contrib.auth import get_user_model; User = get_user_model(); print(User.objects.filter(is_superuser=True).count())" 2>/dev/null | tail -1)

if [ "$SUPERUSER_COUNT" -gt 0 ]; then
    success "Hay $SUPERUSER_COUNT superusuario(s) configurado(s)"
else
    warning "NO hay superusuarios configurados"
    echo "   Ejecutar: docker-compose exec app python manage.py createsuperuser"
fi

echo ""

# 9. Resumen final
echo "======================================"
echo "📊 RESUMEN DE TESTS"
echo "======================================"
echo ""

if [ "$SUPERUSER_COUNT" -gt 0 ] && [ ! -z "$TOKEN" ]; then
    success "Sistema VAVIR Admin está listo para usar"
    echo ""
    info "Acceder al panel de control:"
    echo "   URL: http://localhost:8100/vavir/admin/panel/"
    echo "   Requiere: Login como superusuario Django"
    echo ""
else
    warning "Sistema funcional pero requiere configuración adicional"
    echo ""
    if [ -z "$TOKEN" ]; then
        echo "   ⚠️  Configurar VAVIR_ADMIN_PASSWORD en .env"
    fi
    if [ "$SUPERUSER_COUNT" -eq 0 ]; then
        echo "   ⚠️  Crear superusuario: docker-compose exec app python manage.py createsuperuser"
    fi
    echo ""
fi

echo "📚 Documentación completa: docs/VAVIR_ADMIN_GUIDE.md"
echo ""
