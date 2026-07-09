#!/bin/bash

# Script de Verificación Rápida - COCOGUM Central + VAVIR
# Versión: 1.0
# Fecha: Diciembre 2024

set -e

# Colores
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

# Funciones helper
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[✅ SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[⚠️ WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[❌ ERROR]${NC} $1"
}

log_header() {
    echo -e "\n${BLUE}════════════════════════════════════════${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}════════════════════════════════════════${NC}\n"
}

# Test de endpoint con timeout
test_endpoint() {
    local url=$1
    local name=$2
    local timeout=${3:-10}
    
    if curl -s -f -m "$timeout" "$url" > /dev/null 2>&1; then
        log_success "$name: Respondiendo"
        return 0
    else
        log_error "$name: No responde"
        return 1
    fi
}

# Test de endpoint con HTTPS
test_https_endpoint() {
    local url=$1
    local name=$2
    local timeout=${3:-10}
    
    if curl -k -s -f -m "$timeout" "$url" > /dev/null 2>&1; then
        log_success "$name: Respondiendo (HTTPS)"
        return 0
    else
        log_error "$name: No responde (HTTPS)"
        return 1
    fi
}

# Verificar COCOGUM Central
check_cocogum_central() {
    log_header "VERIFICANDO COCOGUM CENTRAL"
    
    local success_count=0
    local total_tests=4
    
    # Verificar si los servicios están corriendo
    log_info "Verificando servicios Docker..."
    if docker-compose ps | grep -q "Up"; then
        log_success "Servicios Docker corriendo"
        ((success_count++))
    else
        log_error "Servicios Docker no están corriendo"
        log_info "Para iniciar: docker-compose -f docker-compose.local.yml up -d"
    fi
    
    # Test de endpoints
    log_info "Probando endpoints..."
    
    # Endpoint principal
    if test_endpoint "http://localhost:8000/" "Aplicación principal"; then
        ((success_count++))
    fi
    
    # API health check
    if test_endpoint "http://localhost:8000/api/health/" "API Health Check"; then
        ((success_count++))
    fi
    
    # Admin
    if test_endpoint "http://localhost:8000/admin/" "Panel Admin"; then
        ((success_count++))
    fi
    
    # Resumen COCOGUM Central
    echo ""
    if [[ $success_count -eq $total_tests ]]; then
        log_success "COCOGUM Central: Completamente funcional ($success_count/$total_tests)"
    elif [[ $success_count -gt 0 ]]; then
        log_warning "COCOGUM Central: Parcialmente funcional ($success_count/$total_tests)"
    else
        log_error "COCOGUM Central: No funcional ($success_count/$total_tests)"
    fi
    
    return $success_count
}

# Verificar Stack VAVIR
check_vavir_stack() {
    log_header "VERIFICANDO STACK VAVIR INDEPENDIENTE"
    
    local success_count=0
    local total_tests=6
    
    # Verificar si los servicios VAVIR están corriendo
    log_info "Verificando servicios VAVIR..."
    if docker-compose -f docker-compose.vavir.yml ps 2>/dev/null | grep -q "Up"; then
        log_success "Servicios VAVIR corriendo"
        ((success_count++))
    else
        log_error "Servicios VAVIR no están corriendo"
        log_info "Para iniciar: ./deploy_vavir.sh"
    fi
    
    # Test de endpoints VAVIR
    log_info "Probando endpoints VAVIR..."
    
    # API Gateway principal
    if test_https_endpoint "https://localhost/health" "VAVIR Gateway"; then
        ((success_count++))
    fi
    
    # Auth Service
    if test_https_endpoint "https://localhost/health/auth" "Auth Service"; then
        ((success_count++))
    fi
    
    # VAVIR Service
    if test_https_endpoint "https://localhost/health/vavir" "VAVIR Service"; then
        ((success_count++))
    fi
    
    # Auth Service directo
    if test_endpoint "http://localhost:9002/health" "Auth Service (directo)"; then
        ((success_count++))
    fi
    
    # VAVIR Service directo
    if test_endpoint "http://localhost:9001/health" "VAVIR Service (directo)"; then
        ((success_count++))
    fi
    
    # Resumen VAVIR
    echo ""
    if [[ $success_count -eq $total_tests ]]; then
        log_success "Stack VAVIR: Completamente funcional ($success_count/$total_tests)"
    elif [[ $success_count -gt 0 ]]; then
        log_warning "Stack VAVIR: Parcialmente funcional ($success_count/$total_tests)"
    else
        log_error "Stack VAVIR: No funcional ($success_count/$total_tests)"
    fi
    
    return $success_count
}

# Verificar bases de datos
check_databases() {
    log_header "VERIFICANDO BASES DE DATOS"
    
    local success_count=0
    local total_tests=3
    
    # Base de datos COCOGUM Central
    log_info "Verificando DB COCOGUM Central..."
    if docker-compose exec db pg_isready -U postgres > /dev/null 2>&1; then
        log_success "Base de datos COCOGUM Central: Activa"
        ((success_count++))
    else
        log_error "Base de datos COCOGUM Central: No disponible"
    fi
    
    # Base de datos VAVIR
    log_info "Verificando DB VAVIR..."
    if docker-compose -f docker-compose.vavir.yml exec vavir-db pg_isready -U postgres > /dev/null 2>&1; then
        log_success "Base de datos VAVIR: Activa"
        ((success_count++))
    else
        log_error "Base de datos VAVIR: No disponible"
    fi
    
    # Redis VAVIR
    log_info "Verificando Redis VAVIR..."
    if docker-compose -f docker-compose.vavir.yml exec redis redis-cli ping 2>/dev/null | grep -q "PONG"; then
        log_success "Redis VAVIR: Activo"
        ((success_count++))
    else
        log_error "Redis VAVIR: No disponible"
    fi
    
    # Resumen bases de datos
    echo ""
    if [[ $success_count -eq $total_tests ]]; then
        log_success "Bases de datos: Todas activas ($success_count/$total_tests)"
    elif [[ $success_count -gt 0 ]]; then
        log_warning "Bases de datos: Algunas activas ($success_count/$total_tests)"
    else
        log_error "Bases de datos: Ninguna disponible ($success_count/$total_tests)"
    fi
    
    return $success_count
}

# Verificar conectividad entre servicios
check_connectivity() {
    log_header "VERIFICANDO CONECTIVIDAD INTER-SERVICIOS"
    
    local success_count=0
    local total_tests=2
    
    # Auth Service puede acceder a DB COCOGUM Central
    log_info "Verificando Auth Service → COCOGUM Central DB..."
    if docker-compose -f docker-compose.vavir.yml exec auth-service python -c "
import psycopg2
try:
    conn = psycopg2.connect(host='cocogum_central_db-1', user='postgres', password='postgres_password', database='cocogum_central')
    conn.close()
    print('OK')
except: 
    print('ERROR')
" 2>/dev/null | grep -q "OK"; then
        log_success "Auth Service puede acceder a COCOGUM Central DB"
        ((success_count++))
    else
        log_error "Auth Service no puede acceder a COCOGUM Central DB"
    fi
    
    # VAVIR Service puede acceder a Auth Service
    log_info "Verificando VAVIR Service → Auth Service..."
    if docker-compose -f docker-compose.vavir.yml exec vavir curl -f http://auth-service:9002/health > /dev/null 2>&1; then
        log_success "VAVIR Service puede acceder a Auth Service"
        ((success_count++))
    else
        log_error "VAVIR Service no puede acceder a Auth Service"
    fi
    
    # Resumen conectividad
    echo ""
    if [[ $success_count -eq $total_tests ]]; then
        log_success "Conectividad: Todos los servicios conectados ($success_count/$total_tests)"
    elif [[ $success_count -gt 0 ]]; then
        log_warning "Conectividad: Algunos servicios conectados ($success_count/$total_tests)"
    else
        log_error "Conectividad: Servicios desconectados ($success_count/$total_tests)"
    fi
    
    return $success_count
}

# Mostrar información del sistema
show_system_info() {
    log_header "INFORMACIÓN DEL SISTEMA"
    
    echo "🐳 Docker:"
    echo "   Versión: $(docker --version)"
    echo "   Compose: $(docker-compose --version)"
    echo ""
    
    echo "🖥️ Sistema:"
    echo "   OS: $(uname -s)"
    echo "   Kernel: $(uname -r)"
    echo "   Uptime: $(uptime -p 2>/dev/null || uptime)"
    echo ""
    
    echo "💾 Recursos:"
    echo "   Memoria: $(free -h | grep Mem | awk '{print $3"/"$2}')"
    echo "   Disco: $(df -h / | tail -1 | awk '{print $3"/"$2" ("$5" usado)"}')"
    echo ""
    
    echo "🌐 Puertos en uso:"
    netstat -tlnp 2>/dev/null | grep -E ':8000|:9001|:9002|:443' | while read line; do
        echo "   $line"
    done || log_info "No se pudo obtener información de puertos"
}

# Mostrar URLs de acceso
show_access_urls() {
    log_header "URLs DE ACCESO"
    
    echo "🏛️ COCOGUM Central:"
    echo "   Aplicación: http://localhost:8000/"
    echo "   Admin:      http://localhost:8000/admin/"
    echo "   API:        http://localhost:8000/api/"
    echo ""
    
    echo "🛡️ VAVIR Independiente:"
    echo "   Gateway:    https://localhost/"
    echo "   Health:     https://localhost/health"
    echo "   Auth API:   https://localhost/api/v1/auth/"
    echo "   VAVIR API:  https://localhost/api/v1/transactions/"
    echo ""
    
    echo "🔧 Servicios directos:"
    echo "   Auth Service:  http://localhost:9002/"
    echo "   VAVIR Service: http://localhost:9001/"
}

# Mostrar comandos útiles
show_useful_commands() {
    log_header "COMANDOS ÚTILES"
    
    echo "🏛️ COCOGUM Central:"
    echo "   Iniciar:    docker-compose -f docker-compose.local.yml up -d"
    echo "   Parar:      docker-compose -f docker-compose.local.yml down"
    echo "   Logs:       docker-compose -f docker-compose.local.yml logs -f"
    echo "   Shell:      docker-compose -f docker-compose.local.yml exec app bash"
    echo ""
    
    echo "🛡️ VAVIR Independiente:"
    echo "   Desplegar:  ./deploy_vavir.sh"
    echo "   Parar:      docker-compose -f docker-compose.vavir.yml down"
    echo "   Logs:       docker-compose -f docker-compose.vavir.yml logs -f"
    echo "   Backup:     ./backup_vavir.sh"
    echo ""
    
    echo "🔍 Monitoreo:"
    echo "   Estado:     ./check_system.sh"
    echo "   Health:     curl -k https://localhost/health"
    echo "   Métricas:   docker stats"
}

# Función principal de verificación
main() {
    log_header "VERIFICACIÓN DEL SISTEMA COCOGUM + VAVIR"
    
    local cocogum_score=0
    local vavir_score=0
    local db_score=0
    local connectivity_score=0
    
    # Ejecutar verificaciones
    check_cocogum_central && cocogum_score=$?
    check_vavir_stack && vavir_score=$?
    check_databases && db_score=$?
    check_connectivity && connectivity_score=$?
    
    # Mostrar información adicional
    show_system_info
    show_access_urls
    show_useful_commands
    
    # Resumen final
    log_header "RESUMEN FINAL"
    
    local total_score=$((cocogum_score + vavir_score + db_score + connectivity_score))
    local max_score=15  # 4+6+3+2
    
    if [[ $total_score -eq $max_score ]]; then
        log_success "🎉 SISTEMA COMPLETAMENTE FUNCIONAL ($total_score/$max_score puntos)"
        log_success "Todos los servicios están operativos y conectados"
    elif [[ $total_score -gt $((max_score * 75 / 100)) ]]; then
        log_success "✅ SISTEMA MAYORMENTE FUNCIONAL ($total_score/$max_score puntos)"
        log_info "La mayoría de los servicios están operativos"
    elif [[ $total_score -gt $((max_score * 50 / 100)) ]]; then
        log_warning "⚠️ SISTEMA PARCIALMENTE FUNCIONAL ($total_score/$max_score puntos)"
        log_info "Algunos servicios necesitan atención"
    else
        log_error "❌ SISTEMA CON PROBLEMAS SIGNIFICATIVOS ($total_score/$max_score puntos)"
        log_info "Múltiples servicios requieren intervención"
    fi
    
    echo ""
    log_info "Puntuación detallada:"
    echo "   🏛️ COCOGUM Central: $cocogum_score/4"
    echo "   🛡️ VAVIR Stack:     $vavir_score/6"
    echo "   💾 Bases de datos:  $db_score/3"
    echo "   🔗 Conectividad:    $connectivity_score/2"
    
    # Sugerencias basadas en el estado
    echo ""
    if [[ $cocogum_score -lt 4 ]]; then
        log_info "💡 Para COCOGUM Central: docker-compose -f docker-compose.local.yml up --build -d"
    fi
    
    if [[ $vavir_score -lt 6 ]]; then
        log_info "💡 Para VAVIR: ./deploy_vavir.sh"
    fi
    
    if [[ $connectivity_score -lt 2 ]]; then
        log_info "💡 Para conectividad: Verificar redes Docker y variables de entorno"
    fi
}

# Funciones de ayuda
show_help() {
    echo "Uso: $0 [opciones]"
    echo ""
    echo "Opciones:"
    echo "  --help, -h           Mostrar esta ayuda"
    echo "  --cocogum-only       Solo verificar COCOGUM Central"
    echo "  --vavir-only         Solo verificar stack VAVIR"
    echo "  --db-only            Solo verificar bases de datos"
    echo "  --connectivity-only  Solo verificar conectividad"
    echo "  --system-info        Solo mostrar información del sistema"
    echo "  --quick              Verificación rápida (sin conectividad)"
    echo ""
    echo "Este script verifica el estado completo del sistema COCOGUM + VAVIR"
    echo "y proporciona información útil para troubleshooting."
}

# Manejar argumentos
case "${1:-}" in
    --help|-h)
        show_help
        exit 0
        ;;
    --cocogum-only)
        check_cocogum_central
        ;;
    --vavir-only)
        check_vavir_stack
        ;;
    --db-only)
        check_databases
        ;;
    --connectivity-only)
        check_connectivity
        ;;
    --system-info)
        show_system_info
        show_access_urls
        show_useful_commands
        ;;
    --quick)
        check_cocogum_central
        check_vavir_stack
        check_databases
        ;;
    "")
        main
        ;;
    *)
        echo "Opción desconocida: $1"
        show_help
        exit 1
        ;;
esac