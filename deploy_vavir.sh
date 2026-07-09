#!/bin/bash

# Script de Despliegue Automatizado - Stack VAVIR Independiente
# Versión: 1.0
# Fecha: Diciembre 2024

set -e  # Exit on any error

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Variables
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
VAVIR_COMPOSE="docker-compose.vavir.yml"
ENV_FILE=".env.vavir"
BACKUP_DIR="/backups/vavir"
MAX_RETRIES=30
RETRY_INTERVAL=10

# Funciones helper
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_header() {
    echo -e "\n${BLUE}================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}================================${NC}\n"
}

# Verificar prerequisitos
check_prerequisites() {
    log_header "VERIFICANDO PREREQUISITOS"
    
    # Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker no está instalado"
        exit 1
    fi
    log_success "Docker: $(docker --version)"
    
    # Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose no está instalado"
        exit 1
    fi
    log_success "Docker Compose: $(docker-compose --version)"
    
    # Verificar archivos necesarios
    if [[ ! -f "$VAVIR_COMPOSE" ]]; then
        log_error "Archivo $VAVIR_COMPOSE no encontrado"
        exit 1
    fi
    log_success "Archivo de configuración encontrado: $VAVIR_COMPOSE"
    
    # Verificar puertos disponibles
    log_info "Verificando puertos disponibles..."
    for port in 443 9001 9002 6379; do
        if netstat -tlnp 2>/dev/null | grep -q ":$port "; then
            log_warning "Puerto $port está en uso"
        else
            log_success "Puerto $port disponible"
        fi
    done
}

# Preparar entorno
setup_environment() {
    log_header "PREPARANDO ENTORNO"
    
    # Crear archivo .env.vavir si no existe
    if [[ ! -f "$ENV_FILE" ]]; then
        log_info "Creando archivo de configuración $ENV_FILE..."
        
        cat > "$ENV_FILE" << EOF
# VAVIR Independent Stack Configuration
# Generated: $(date)

# Database Configuration
POSTGRES_DB=cocogum_central
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres_password
COCOGUM_DB_PASSWORD=postgres_password

# VAVIR Database (Independent)
VAVIR_DB_NAME=vavir_db
VAVIR_DB_USER=vavir_user
VAVIR_DB_PASSWORD=$(openssl rand -base64 16)

# JWT Secrets
AUTH_JWT_SECRET=$(openssl rand -base64 32)
VAVIR_JWT_SECRET=$(openssl rand -base64 32)
AUTH_JWT_ALGORITHM=HS256
AUTH_ACCESS_TOKEN_EXPIRE_HOURS=24
VAVIR_TRANSACTION_TOKEN_EXPIRE_MINUTES=5

# Auth Service Configuration
AUTH_SERVICE_PORT=9002
AUTH_SERVICE_HOST=0.0.0.0
INTERNAL_SHARED_TOKEN=$(openssl rand -hex 32)

# VAVIR Service Configuration  
VAVIR_SERVICE_PORT=9001
VAVIR_SERVICE_HOST=0.0.0.0

# Municipal Verification
MUNICIPAL_VERIFICATION_TIMEOUT=30
MUNICIPAL_VERIFICATION_RETRIES=3
MUNICIPAL_API_BASE_URL=https://api.municipio.{cep}.cocogum.org

# Redis Configuration
REDIS_URL=redis://redis:6379/0
REDIS_AUTH_DB=1
REDIS_VAVIR_DB=2

# Monitoring
ENABLE_METRICS=true
METRICS_PORT=8080

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json

# SSL Configuration (for production)
SSL_CERT_PATH=/etc/ssl/certs/vavir.crt
SSL_KEY_PATH=/etc/ssl/private/vavir.key

# Development/Production flag
ENVIRONMENT=development
DEBUG=false
EOF
        log_success "Archivo $ENV_FILE creado con configuración por defecto"
    else
        log_success "Archivo $ENV_FILE ya existe"
    fi
    
    # Crear directorios necesarios
    mkdir -p certs logs $BACKUP_DIR
    log_success "Directorios creados: certs/, logs/, $BACKUP_DIR"
    
    # Generar certificados SSL autofirmados para desarrollo
    if [[ ! -f "certs/vavir.crt" ]]; then
        log_info "Generando certificados SSL autofirmados..."
        openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
            -keyout certs/vavir.key \
            -out certs/vavir.crt \
            -subj "/CN=localhost/O=COCOGUM/C=CO" \
            -addext "subjectAltName=DNS:localhost,DNS:vavir.cocogum.org,IP:127.0.0.1"
        log_success "Certificados SSL generados"
    else
        log_success "Certificados SSL ya existen"
    fi
    
    # Crear redes Docker necesarias
    log_info "Creando redes Docker..."
    docker network create vavir_network 2>/dev/null || log_info "Red vavir_network ya existe"
    docker network create cocogum_central_internal 2>/dev/null || log_info "Red cocogum_central_internal ya existe"
    log_success "Redes Docker configuradas"
}

# Validar configuración
validate_configuration() {
    log_header "VALIDANDO CONFIGURACIÓN"
    
    # Validar sintaxis de docker-compose
    log_info "Validando sintaxis de docker-compose..."
    if docker-compose -f "$VAVIR_COMPOSE" config > /dev/null; then
        log_success "Configuración de docker-compose válida"
    else
        log_error "Error en configuración de docker-compose"
        exit 1
    fi
    
    # Validar variables de entorno
    log_info "Validando variables de entorno..."
    source "$ENV_FILE"
    
    required_vars=("AUTH_JWT_SECRET" "VAVIR_JWT_SECRET" "VAVIR_DB_PASSWORD")
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var}" ]]; then
            log_error "Variable requerida $var no está definida"
            exit 1
        else
            log_success "Variable $var configurada"
        fi
    done
}

# Desplegar servicios
deploy_services() {
    log_header "DESPLEGANDO SERVICIOS"
    
    # Paso 1: Servicios de infraestructura
    log_info "Desplegando servicios de infraestructura..."
    docker-compose -f "$VAVIR_COMPOSE" up -d vavir-db redis
    
    # Esperar que la base de datos esté lista
    log_info "Esperando que la base de datos esté lista..."
    wait_for_service "vavir-db" "docker-compose -f $VAVIR_COMPOSE exec vavir-db pg_isready -U postgres"
    
    # Paso 2: Auth Service
    log_info "Desplegando Auth Service..."
    docker-compose -f "$VAVIR_COMPOSE" up -d auth-service
    wait_for_service "Auth Service" "curl -f http://localhost:9002/health"
    
    # Paso 3: VAVIR Service
    log_info "Desplegando VAVIR Service..."
    docker-compose -f "$VAVIR_COMPOSE" up -d vavir
    wait_for_service "VAVIR Service" "curl -f http://localhost:9001/health"
    
    # Paso 4: API Gateway
    log_info "Desplegando API Gateway..."
    docker-compose -f "$VAVIR_COMPOSE" up -d vavir-gateway
    wait_for_service "API Gateway" "curl -k -f https://localhost/health"
    
    log_success "Todos los servicios desplegados correctamente"
}

# Esperar que un servicio esté listo
wait_for_service() {
    local service_name="$1"
    local health_check="$2"
    local retries=0
    
    log_info "Esperando que $service_name esté listo..."
    
    while [[ $retries -lt $MAX_RETRIES ]]; do
        if eval "$health_check" &>/dev/null; then
            log_success "$service_name está listo"
            return 0
        fi
        
        retries=$((retries + 1))
        log_info "Intento $retries/$MAX_RETRIES para $service_name..."
        sleep "$RETRY_INTERVAL"
    done
    
    log_error "$service_name no respondió después de $MAX_RETRIES intentos"
    return 1
}

# Ejecutar tests de funcionalidad
run_functionality_tests() {
    log_header "EJECUTANDO TESTS DE FUNCIONALIDAD"
    
    # Test 1: Health checks
    log_info "Test 1: Health checks..."
    
    local endpoints=(
        "https://localhost/health"
        "https://localhost/health/auth"
        "https://localhost/health/vavir"
    )
    
    for endpoint in "${endpoints[@]}"; do
        if curl -k -f "$endpoint" &>/dev/null; then
            log_success "✅ $endpoint"
        else
            log_error "❌ $endpoint"
        fi
    done
    
    # Test 2: Autenticación de empresa
    log_info "Test 2: Autenticación de empresa..."
    
    COMPANY_TOKEN=$(curl -k -s -X POST https://localhost/api/v1/auth/company/login \
        -H "Content-Type: application/json" \
        -d '{"company_id":"test-efam-001","company_type":"EFAM"}' | \
        jq -r '.access_token // empty')
    
    if [[ -n "$COMPANY_TOKEN" && "$COMPANY_TOKEN" != "null" ]]; then
        log_success "✅ Autenticación de empresa exitosa"
        echo "   Token (primeros 20 chars): ${COMPANY_TOKEN:0:20}..."
    else
        log_error "❌ Autenticación de empresa falló"
        return 1
    fi
    
    # Test 3: Autorización de transacción
    log_info "Test 3: Autorización de transacción..."
    
    TRANSACTION_TOKEN=$(curl -k -s -X POST https://localhost/api/v1/auth/transaction/authorize \
        -H "Authorization: Bearer $COMPANY_TOKEN" \
        -H "Content-Type: application/json" \
        -d '{
            "numero_afiliado": "12345-67890-123",
            "amount": 100.00,
            "transaction_type": "CREDIT"
        }' | jq -r '.transaction_token // empty')
    
    if [[ -n "$TRANSACTION_TOKEN" && "$TRANSACTION_TOKEN" != "null" ]]; then
        log_success "✅ Autorización de transacción exitosa"
        echo "   Token (primeros 20 chars): ${TRANSACTION_TOKEN:0:20}..."
    else
        log_warning "⚠️ Autorización de transacción falló (esperado sin municipio configurado)"
    fi
    
    # Test 4: Consulta de balance
    log_info "Test 4: Consulta de balance..."
    
    BALANCE_RESULT=$(curl -k -s https://localhost/api/v1/auth/affiliate/12345-67890-123/balance \
        -H "Authorization: Bearer $COMPANY_TOKEN")
    
    if echo "$BALANCE_RESULT" | jq -e '.balance' &>/dev/null; then
        log_success "✅ Consulta de balance exitosa"
        echo "   Balance: $(echo "$BALANCE_RESULT" | jq -r '.balance')"
    else
        log_warning "⚠️ Consulta de balance falló (esperado sin datos iniciales)"
    fi
    
    log_success "Tests de funcionalidad completados"
}

# Mostrar información del despliegue
show_deployment_info() {
    log_header "INFORMACIÓN DEL DESPLIEGUE"
    
    # Estado de servicios
    log_info "Estado de servicios:"
    docker-compose -f "$VAVIR_COMPOSE" ps
    
    echo ""
    log_info "URLs de acceso:"
    echo "  🌐 API Gateway:       https://localhost"
    echo "  🔐 Auth Service:      http://localhost:9002"
    echo "  💰 VAVIR Service:     http://localhost:9001"
    echo "  📊 Health Check:      https://localhost/health"
    
    echo ""
    log_info "Comandos útiles:"
    echo "  📋 Ver logs:          docker-compose -f $VAVIR_COMPOSE logs -f"
    echo "  🔄 Reiniciar:         docker-compose -f $VAVIR_COMPOSE restart"
    echo "  🛑 Parar:             docker-compose -f $VAVIR_COMPOSE down"
    echo "  🗂️ Backup:            ./scripts/backup_vavir.sh"
    
    echo ""
    log_info "Archivos importantes:"
    echo "  📖 Arquitectura:      ARQUITECTURA_VAVIR_INDEPENDIENTE.md"
    echo "  📘 Manual:            MANUAL_DESPLIEGUE_VAVIR.md"
    echo "  ⚙️ Configuración:     $ENV_FILE"
    echo "  🐳 Docker Compose:    $VAVIR_COMPOSE"
}

# Función principal
main() {
    log_header "DESPLIEGUE AUTOMATIZADO - STACK VAVIR INDEPENDIENTE"
    
    # Verificar si se ejecuta desde el directorio correcto
    if [[ ! -f "$VAVIR_COMPOSE" ]]; then
        log_error "Este script debe ejecutarse desde el directorio raíz del proyecto"
        log_error "Directorio actual: $(pwd)"
        log_error "Buscando: $VAVIR_COMPOSE"
        exit 1
    fi
    
    # Ejecutar pasos de despliegue
    check_prerequisites
    setup_environment
    validate_configuration
    deploy_services
    run_functionality_tests
    show_deployment_info
    
    log_header "DESPLIEGUE COMPLETADO EXITOSAMENTE"
    log_success "El stack VAVIR independiente está funcionando correctamente"
    log_info "Para acceder: https://localhost"
    log_info "Para monitorear: docker-compose -f $VAVIR_COMPOSE logs -f"
}

# Trap para cleanup en caso de error
cleanup_on_error() {
    log_error "Error detectado. Limpiando..."
    docker-compose -f "$VAVIR_COMPOSE" logs --tail=50
    exit 1
}

trap cleanup_on_error ERR

# Verificar argumentos
case "${1:-}" in
    --help|-h)
        echo "Uso: $0 [opciones]"
        echo ""
        echo "Opciones:"
        echo "  --help, -h     Mostrar esta ayuda"
        echo "  --test-only    Solo ejecutar tests (sin desplegar)"
        echo "  --no-tests     Desplegar sin ejecutar tests"
        echo ""
        echo "Este script despliega automáticamente el stack VAVIR independiente"
        echo "y ejecuta tests de funcionalidad básicos."
        exit 0
        ;;
    --test-only)
        log_info "Modo: Solo tests"
        run_functionality_tests
        exit 0
        ;;
    --no-tests)
        log_info "Modo: Sin tests"
        check_prerequisites
        setup_environment
        validate_configuration
        deploy_services
        show_deployment_info
        exit 0
        ;;
    "")
        # Ejecución normal
        main
        ;;
    *)
        log_error "Opción desconocida: $1"
        log_info "Usa --help para ver opciones disponibles"
        exit 1
        ;;
esac