#!/bin/bash

################################################################################
# SCRIPT DE SETUP AUTOMÁTICO - TIENDA VIRTUAL CON VAVIR
# Para: Portales municipales (portal_colombia, portal_brasil, etc.)
# Autor: COCOGUM Central
# Fecha: Octubre 2025
################################################################################

set -e  # Exit on error

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Banner
echo -e "${BLUE}"
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║         COCOGUM - Setup Tienda Virtual + VAVIR                 ║"
echo "║         Para Portales Municipales                               ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Variables de configuración
PORTAL_NAME=""
CEP_CODE=""
COCOGUM_TOKEN=""
PORTAL_PATH=""

################################################################################
# FUNCIONES AUXILIARES
################################################################################

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

check_command() {
    if command -v $1 &> /dev/null; then
        print_success "$1 está instalado"
        return 0
    else
        print_error "$1 no está instalado"
        return 1
    fi
}

################################################################################
# PASO 1: VERIFICAR PREREQUISITOS
################################################################################

echo -e "\n${BLUE}[1/8] Verificando prerequisitos...${NC}"

check_command python3 || exit 1
check_command pip3 || exit 1
check_command psql || print_warning "PostgreSQL no detectado (opcional si usas DB remota)"
check_command git || exit 1

print_success "Todos los prerequisitos están instalados"

################################################################################
# PASO 2: RECOPILAR INFORMACIÓN DEL PORTAL
################################################################################

echo -e "\n${BLUE}[2/8] Configuración del portal...${NC}"

read -p "Nombre del portal (ej: portal_colombia): " PORTAL_NAME
read -p "Código CEP del municipio (5 dígitos): " CEP_CODE
read -p "Token de autenticación COCOGUM Central: " COCOGUM_TOKEN
read -p "Ruta completa del portal (ej: /home/user/portal_colombia): " PORTAL_PATH

# Validaciones básicas
if [ -z "$PORTAL_NAME" ] || [ -z "$CEP_CODE" ] || [ -z "$COCOGUM_TOKEN" ] || [ -z "$PORTAL_PATH" ]; then
    print_error "Todos los campos son obligatorios"
    exit 1
fi

if [ ${#CEP_CODE} -ne 5 ]; then
    print_error "El código CEP debe tener exactamente 5 dígitos"
    exit 1
fi

if [ ! -d "$PORTAL_PATH" ]; then
    print_error "El directorio $PORTAL_PATH no existe"
    exit 1
fi

print_success "Configuración validada"

################################################################################
# PASO 3: CREAR ESTRUCTURA DE CARPETAS
################################################################################

echo -e "\n${BLUE}[3/8] Creando estructura de carpetas...${NC}"

cd "$PORTAL_PATH"

# Crear directorios necesarios
mkdir -p tienda/{migrations,tests}
mkdir -p static/tienda/{css,js,img/productos}
mkdir -p templates/tienda
mkdir -p templates/acreditacion
mkdir -p media/{productos,acreditacion/{cedulas,rut,camara,financieros,certificados}}
mkdir -p config

print_success "Estructura de carpetas creada"

################################################################################
# PASO 4: COPIAR ARCHIVOS BASE DESDE COCOGUM_CENTRAL
################################################################################

echo -e "\n${BLUE}[4/8] Copiando archivos base desde recursos generales de empresas...${NC}"

# COCOGUM_PATH: instalación de cocogum_central (para documentación de referencia)
COCOGUM_PATH="/home/cocogum_central/cocogum_central"
# RECURSOS_EMPRESAS_PATH: paquetes de uso general para entregar a cada empresa/portal
# (separado de cocogum_central, ver i:/cocogum/recursos_generales_empresas/README.md)
RECURSOS_EMPRESAS_PATH="/home/cocogum_central/recursos_generales_empresas"

# Copiar pasarelas
if [ -d "$RECURSOS_EMPRESAS_PATH/pasarelas" ]; then
    cp "$RECURSOS_EMPRESAS_PATH/pasarelas/tienda-virtual-vavir.html" "templates/tienda/index.html"
    cp "$RECURSOS_EMPRESAS_PATH/pasarelas/configurador-tienda-vavir.html" "templates/tienda/configurador.html"
    cp "$RECURSOS_EMPRESAS_PATH/pasarelas/acreditacion-negocios.html" "templates/acreditacion/formulario-empresa.html"
    cp "$RECURSOS_EMPRESAS_PATH/pasarelas/vavir-gateway.js" "static/tienda/js/"
    cp "$RECURSOS_EMPRESAS_PATH/pasarelas/business-accreditation-api.js" "static/tienda/js/"
    cp "$RECURSOS_EMPRESAS_PATH/pasarelas/config.example.json" "config/vavir-config.json"
    
    print_success "Archivos de pasarelas copiados"
else
    print_warning "Directorio de pasarelas no encontrado en $RECURSOS_EMPRESAS_PATH - deberás copiarlos manualmente"
fi

################################################################################
# PASO 5: GENERAR CONFIGURACIÓN
################################################################################

echo -e "\n${BLUE}[5/8] Generando configuración...${NC}"

# Actualizar config.json con datos del portal
cat > "config/vavir-config.json" <<EOF
{
  "version": "1.0.0",
  "municipality": {
    "name": "$PORTAL_NAME",
    "cep_code": "$CEP_CODE",
    "admin_email": "admin@${PORTAL_NAME}.gov.co",
    "contact_phone": "+57 1 234-5678",
    "timezone": "America/Bogota"
  },
  "cocogum_central": {
    "base_url": "https://central.cocogum.org",
    "auth_token": "$COCOGUM_TOKEN",
    "api_version": "v1",
    "timeout": 30000,
    "retry_attempts": 3
  },
  "vavir_settings": {
    "enabled": true,
    "commission_rate": 0.025,
    "min_transaction": 1000,
    "max_transaction": 50000000,
    "currency": "VAVIR",
    "decimal_places": 2
  },
  "store_settings": {
    "max_products": 15,
    "product_grid": "3x5",
    "max_image_size_mb": 5,
    "allowed_image_types": ["jpg", "jpeg", "png", "webp"],
    "enable_inventory": true,
    "enable_reviews": false
  },
  "business_accreditation": {
    "enabled": true,
    "required_documents": [
      "cedula_representante",
      "rut_empresa",
      "camara_comercio",
      "estados_financieros",
      "certificado_productivo"
    ],
    "max_file_size_mb": 10,
    "allowed_file_types": ["pdf", "jpg", "png", "doc", "docx"],
    "review_period_days": 15
  },
  "generated_by": "COCOGUM Setup Script",
  "generated_at": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
}
EOF

print_success "Archivo de configuración generado: config/vavir-config.json"

# Agregar variables al .env si existe
if [ -f ".env" ]; then
    echo "" >> .env
    echo "# Configuración COCOGUM VAVIR - Agregado $(date)" >> .env
    echo "COCOGUM_CENTRAL_URL=https://central.cocogum.org" >> .env
    echo "COCOGUM_AUTH_TOKEN=$COCOGUM_TOKEN" >> .env
    echo "PORTAL_CEP_CODE=$CEP_CODE" >> .env
    echo "PORTAL_NAME=$PORTAL_NAME" >> .env
    echo "VAVIR_ENABLED=True" >> .env
    
    print_success "Variables agregadas a .env"
else
    # Crear nuevo .env
    cat > .env <<EOF
# Configuración COCOGUM VAVIR
COCOGUM_CENTRAL_URL=https://central.cocogum.org
COCOGUM_AUTH_TOKEN=$COCOGUM_TOKEN
PORTAL_CEP_CODE=$CEP_CODE
PORTAL_NAME=$PORTAL_NAME
VAVIR_ENABLED=True

# Base de datos (ajustar según tu configuración)
DATABASE_URL=postgresql://postgres:password@localhost:5432/${PORTAL_NAME}

# Redis
REDIS_URL=redis://localhost:6379/0

# Django
DEBUG=False
SECRET_KEY=$(python3 -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')
EOF

    print_success "Archivo .env creado"
fi

################################################################################
# PASO 6: CREAR APP DJANGO TIENDA
################################################################################

echo -e "\n${BLUE}[6/8] Creando app Django 'tienda'...${NC}"

# __init__.py
touch tienda/__init__.py

# apps.py
cat > tienda/apps.py <<'EOF'
from django.apps import AppConfig

class TiendaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'tienda'
    verbose_name = 'Tienda Virtual VAVIR'
EOF

print_info "Archivos models.py, views.py, urls.py y admin.py deben ser copiados desde GUIA_IMPLEMENTACION_TIENDAS_PORTALES.md"
print_warning "Ver sección 'CÓDIGO BASE PARA IMPLEMENTACIÓN' en la guía"

################################################################################
# PASO 7: TEST DE CONECTIVIDAD
################################################################################

echo -e "\n${BLUE}[7/8] Probando conectividad con COCOGUM Central...${NC}"

HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" \
    -X POST https://central.cocogum.org/api/internal/ping/ \
    -H "X-Auth-Token: $COCOGUM_TOKEN" \
    -H "X-Request-Source: ${PORTAL_NAME}-setup" \
    --connect-timeout 10)

if [ "$HTTP_CODE" -eq 200 ]; then
    print_success "Conectividad con COCOGUM Central: OK"
else
    print_error "Conectividad con COCOGUM Central: FAILED (HTTP $HTTP_CODE)"
    print_warning "Verifica tu token de autenticación y conexión a internet"
fi

################################################################################
# PASO 8: INSTRUCCIONES FINALES
################################################################################

echo -e "\n${BLUE}[8/8] Setup completado!${NC}"

cat <<EOF

${GREEN}═══════════════════════════════════════════════════════════════
  ✅ SETUP COMPLETADO EXITOSAMENTE
═══════════════════════════════════════════════════════════════${NC}

${YELLOW}Próximos pasos:${NC}

1. ${BLUE}Copiar código de models.py, views.py, urls.py y admin.py${NC}
   Ubicación: GUIA_IMPLEMENTACION_TIENDAS_PORTALES.md
   Destino: $PORTAL_PATH/tienda/

2. ${BLUE}Agregar 'tienda' a INSTALLED_APPS${NC}
   Archivo: $PORTAL_PATH/config/settings.py
   Agregar: 'tienda.apps.TiendaConfig',

3. ${BLUE}Agregar URLs de tienda${NC}
   Archivo: $PORTAL_PATH/config/urls.py
   Agregar: path('tienda/', include('tienda.urls')),

4. ${BLUE}Ejecutar migraciones${NC}
   cd $PORTAL_PATH
   python manage.py makemigrations tienda
   python manage.py migrate

5. ${BLUE}Crear superusuario (si no existe)${NC}
   python manage.py createsuperuser

6. ${BLUE}Recopilar archivos estáticos${NC}
   python manage.py collectstatic --noinput

7. ${BLUE}Cargar productos iniciales (máximo 15)${NC}
   Usar el admin de Django: /admin/tienda/producto/

8. ${BLUE}Probar la tienda${NC}
   http://localhost:8000/tienda/

${YELLOW}Archivos importantes creados:${NC}
   - Configuración: $PORTAL_PATH/config/vavir-config.json
   - Variables: $PORTAL_PATH/.env
   - Templates: $PORTAL_PATH/templates/tienda/
   - Static: $PORTAL_PATH/static/tienda/

${YELLOW}Documentación completa:${NC}
   $COCOGUM_PATH/GUIA_IMPLEMENTACION_TIENDAS_PORTALES.md

${GREEN}═══════════════════════════════════════════════════════════════${NC}

${BLUE}¿Necesitas ayuda?${NC}
   Email: soporte@cocogum.org
   Teléfono: +57 1 234-5678

EOF

print_success "Setup script finalizado. ¡Buena suerte! 🚀"
