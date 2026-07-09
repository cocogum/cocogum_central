#!/bin/bash

# Script de Backup Automatizado - Stack VAVIR Independiente
# Versión: 1.0
# Fecha: Diciembre 2024

set -e

# Configuración
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
VAVIR_COMPOSE="docker-compose.vavir.yml"
BACKUP_DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/vavir"
DAILY_BACKUP_DIR="$BACKUP_DIR/daily"
WEEKLY_BACKUP_DIR="$BACKUP_DIR/weekly"
MONTHLY_BACKUP_DIR="$BACKUP_DIR/monthly"
LOG_FILE="$BACKUP_DIR/backup.log"

# Colores
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Funciones helper
log_info() {
    echo -e "[$(date '+%Y-%m-%d %H:%M:%S')] [INFO] $1" | tee -a "$LOG_FILE"
}

log_success() {
    echo -e "[$(date '+%Y-%m-%d %H:%M:%S')] ${GREEN}[SUCCESS]${NC} $1" | tee -a "$LOG_FILE"
}

log_warning() {
    echo -e "[$(date '+%Y-%m-%d %H:%M:%S')] ${YELLOW}[WARNING]${NC} $1" | tee -a "$LOG_FILE"
}

log_error() {
    echo -e "[$(date '+%Y-%m-%d %H:%M:%S')] ${RED}[ERROR]${NC} $1" | tee -a "$LOG_FILE"
}

# Crear directorios de backup
create_backup_directories() {
    log_info "Creando directorios de backup..."
    mkdir -p "$DAILY_BACKUP_DIR" "$WEEKLY_BACKUP_DIR" "$MONTHLY_BACKUP_DIR"
    touch "$LOG_FILE"
    log_success "Directorios de backup creados"
}

# Verificar que los servicios estén corriendo
check_services() {
    log_info "Verificando estado de servicios VAVIR..."
    
    if ! docker-compose -f "$VAVIR_COMPOSE" ps | grep -q "Up"; then
        log_warning "Algunos servicios VAVIR no están corriendo"
        log_info "Servicios actuales:"
        docker-compose -f "$VAVIR_COMPOSE" ps
    else
        log_success "Servicios VAVIR están corriendo"
    fi
}

# Backup de base de datos VAVIR
backup_vavir_database() {
    log_info "Iniciando backup de base de datos VAVIR..."
    
    local backup_file="$DAILY_BACKUP_DIR/vavir_db_$BACKUP_DATE.sql"
    
    if docker-compose -f "$VAVIR_COMPOSE" exec -T vavir-db pg_dump -U vavir_user vavir_db > "$backup_file"; then
        log_success "Backup de base de datos VAVIR completado: $backup_file"
        
        # Comprimir backup
        gzip "$backup_file"
        log_success "Backup comprimido: $backup_file.gz"
        
        # Calcular checksum
        local checksum=$(md5sum "$backup_file.gz" | awk '{print $1}')
        echo "$checksum  $(basename "$backup_file.gz")" > "$backup_file.gz.md5"
        log_info "Checksum MD5: $checksum"
        
        return 0
    else
        log_error "Error en backup de base de datos VAVIR"
        return 1
    fi
}

# Backup de datos de Redis
backup_redis_data() {
    log_info "Iniciando backup de datos Redis..."
    
    local backup_file="$DAILY_BACKUP_DIR/redis_$BACKUP_DATE.rdb"
    
    # Crear snapshot de Redis
    if docker-compose -f "$VAVIR_COMPOSE" exec -T redis redis-cli BGSAVE; then
        sleep 5  # Esperar que complete el BGSAVE
        
        # Copiar archivo RDB
        if docker-compose -f "$VAVIR_COMPOSE" exec -T redis cat /data/dump.rdb > "$backup_file"; then
            log_success "Backup de Redis completado: $backup_file"
            
            # Comprimir backup
            gzip "$backup_file"
            log_success "Backup Redis comprimido: $backup_file.gz"
            
            return 0
        else
            log_error "Error copiando datos de Redis"
            return 1
        fi
    else
        log_error "Error creando snapshot de Redis"
        return 1
    fi
}

# Backup de configuraciones
backup_configurations() {
    log_info "Iniciando backup de configuraciones..."
    
    local config_backup_dir="$DAILY_BACKUP_DIR/configs_$BACKUP_DATE"
    mkdir -p "$config_backup_dir"
    
    # Copiar archivos de configuración
    local config_files=(
        "$VAVIR_COMPOSE"
        ".env.vavir"
        "config/nginx-vavir-gateway.conf"
        "ARQUITECTURA_VAVIR_INDEPENDIENTE.md"
        "MANUAL_DESPLIEGUE_VAVIR.md"
    )
    
    for file in "${config_files[@]}"; do
        if [[ -f "$file" ]]; then
            cp "$file" "$config_backup_dir/"
            log_success "Copiado: $file"
        else
            log_warning "Archivo no encontrado: $file"
        fi
    done
    
    # Copiar directorio de certificados
    if [[ -d "certs" ]]; then
        cp -r certs "$config_backup_dir/"
        log_success "Certificados copiados"
    fi
    
    # Crear tar de configuraciones
    local config_tar="$DAILY_BACKUP_DIR/configs_$BACKUP_DATE.tar.gz"
    tar -czf "$config_tar" -C "$DAILY_BACKUP_DIR" "configs_$BACKUP_DATE"
    rm -rf "$config_backup_dir"
    
    log_success "Backup de configuraciones completado: $config_tar"
}

# Backup de logs
backup_logs() {
    log_info "Iniciando backup de logs..."
    
    local logs_backup_file="$DAILY_BACKUP_DIR/logs_$BACKUP_DATE.tar.gz"
    
    # Crear directorio temporal para logs
    local temp_logs_dir="$DAILY_BACKUP_DIR/temp_logs_$BACKUP_DATE"
    mkdir -p "$temp_logs_dir"
    
    # Exportar logs de cada servicio
    local services=("auth-service" "vavir" "vavir-gateway" "vavir-db" "redis")
    
    for service in "${services[@]}"; do
        local log_file="$temp_logs_dir/${service}_$BACKUP_DATE.log"
        if docker-compose -f "$VAVIR_COMPOSE" logs --no-log-prefix "$service" > "$log_file" 2>/dev/null; then
            log_success "Logs de $service exportados"
        else
            log_warning "No se pudieron exportar logs de $service"
            touch "$log_file"  # Crear archivo vacío
        fi
    done
    
    # Crear tar de logs
    tar -czf "$logs_backup_file" -C "$DAILY_BACKUP_DIR" "temp_logs_$BACKUP_DATE"
    rm -rf "$temp_logs_dir"
    
    log_success "Backup de logs completado: $logs_backup_file"
}

# Backup de estado de Docker
backup_docker_state() {
    log_info "Iniciando backup de estado Docker..."
    
    local docker_backup_file="$DAILY_BACKUP_DIR/docker_state_$BACKUP_DATE.json"
    
    # Crear información de estado
    cat > "$docker_backup_file" << EOF
{
    "backup_date": "$BACKUP_DATE",
    "docker_version": "$(docker --version)",
    "docker_compose_version": "$(docker-compose --version)",
    "services": $(docker-compose -f "$VAVIR_COMPOSE" ps --format json 2>/dev/null || echo "[]"),
    "networks": $(docker network ls --format "{{json .}}" | jq -s '.' 2>/dev/null || echo "[]"),
    "volumes": $(docker volume ls --format "{{json .}}" | jq -s '.' 2>/dev/null || echo "[]")
}
EOF
    
    log_success "Backup de estado Docker completado: $docker_backup_file"
}

# Limpiar backups antiguos
cleanup_old_backups() {
    log_info "Limpiando backups antiguos..."
    
    # Mantener backups diarios de los últimos 7 días
    find "$DAILY_BACKUP_DIR" -name "*.gz" -mtime +7 -delete 2>/dev/null || true
    find "$DAILY_BACKUP_DIR" -name "*.md5" -mtime +7 -delete 2>/dev/null || true
    find "$DAILY_BACKUP_DIR" -name "*.json" -mtime +7 -delete 2>/dev/null || true
    
    # Mantener backups semanales de los últimos 4 semanas
    find "$WEEKLY_BACKUP_DIR" -name "*.gz" -mtime +28 -delete 2>/dev/null || true
    
    # Mantener backups mensuales de los últimos 12 meses
    find "$MONTHLY_BACKUP_DIR" -name "*.gz" -mtime +365 -delete 2>/dev/null || true
    
    log_success "Limpieza de backups antiguos completada"
}

# Crear backup semanal/mensual si corresponde
create_periodic_backups() {
    local day_of_week=$(date +%u)  # 1=Monday, 7=Sunday
    local day_of_month=$(date +%d)
    
    # Backup semanal (todos los domingos)
    if [[ $day_of_week -eq 7 ]]; then
        log_info "Creando backup semanal..."
        local weekly_backup="$WEEKLY_BACKUP_DIR/vavir_weekly_$BACKUP_DATE.tar.gz"
        tar -czf "$weekly_backup" -C "$DAILY_BACKUP_DIR" .
        log_success "Backup semanal creado: $weekly_backup"
    fi
    
    # Backup mensual (el día 1 de cada mes)
    if [[ $day_of_month -eq 01 ]]; then
        log_info "Creando backup mensual..."
        local monthly_backup="$MONTHLY_BACKUP_DIR/vavir_monthly_$BACKUP_DATE.tar.gz"
        tar -czf "$monthly_backup" -C "$DAILY_BACKUP_DIR" .
        log_success "Backup mensual creado: $monthly_backup"
    fi
}

# Verificar integridad de backups
verify_backup_integrity() {
    log_info "Verificando integridad de backups..."
    
    # Verificar checksums MD5
    for md5_file in "$DAILY_BACKUP_DIR"/*.md5; do
        if [[ -f "$md5_file" ]]; then
            if (cd "$DAILY_BACKUP_DIR" && md5sum -c "$(basename "$md5_file")" --quiet); then
                log_success "Checksum válido: $(basename "$md5_file")"
            else
                log_error "Checksum inválido: $(basename "$md5_file")"
            fi
        fi
    done
    
    # Verificar que los archivos de backup no estén vacíos
    for backup_file in "$DAILY_BACKUP_DIR"/*.gz; do
        if [[ -f "$backup_file" ]]; then
            local file_size=$(stat -f%z "$backup_file" 2>/dev/null || stat -c%s "$backup_file" 2>/dev/null || echo "0")
            if [[ $file_size -gt 1000 ]]; then  # Al menos 1KB
                log_success "Tamaño válido: $(basename "$backup_file") ($file_size bytes)"
            else
                log_warning "Archivo muy pequeño: $(basename "$backup_file") ($file_size bytes)"
            fi
        fi
    done
}

# Enviar notificación (opcional)
send_notification() {
    local status=$1
    local message=$2
    
    # Aquí se puede implementar notificación por email, Slack, etc.
    # Por ahora solo log
    if [[ $status == "success" ]]; then
        log_success "BACKUP COMPLETADO: $message"
    else
        log_error "BACKUP FALLIDO: $message"
    fi
}

# Función principal de backup
main() {
    log_info "========================================="
    log_info "INICIANDO BACKUP VAVIR - $BACKUP_DATE"
    log_info "========================================="
    
    local backup_success=true
    
    # Ejecutar pasos de backup
    create_backup_directories
    check_services
    
    # Base de datos VAVIR
    if ! backup_vavir_database; then
        backup_success=false
    fi
    
    # Datos de Redis
    if ! backup_redis_data; then
        backup_success=false
    fi
    
    # Configuraciones
    if ! backup_configurations; then
        backup_success=false
    fi
    
    # Logs
    if ! backup_logs; then
        backup_success=false
    fi
    
    # Estado Docker
    if ! backup_docker_state; then
        backup_success=false
    fi
    
    # Verificar integridad
    verify_backup_integrity
    
    # Crear backups periódicos
    create_periodic_backups
    
    # Limpiar backups antiguos
    cleanup_old_backups
    
    # Resumen final
    log_info "========================================="
    if [[ $backup_success == true ]]; then
        log_success "BACKUP COMPLETADO EXITOSAMENTE"
        log_info "Ubicación: $DAILY_BACKUP_DIR"
        log_info "Archivos creados:"
        ls -la "$DAILY_BACKUP_DIR"/*"$BACKUP_DATE"* 2>/dev/null || true
        send_notification "success" "Backup diario completado"
    else
        log_error "BACKUP COMPLETADO CON ERRORES"
        send_notification "error" "Backup diario falló parcialmente"
    fi
    log_info "========================================="
}

# Función de ayuda
show_help() {
    echo "Uso: $0 [opciones]"
    echo ""
    echo "Opciones:"
    echo "  --help, -h          Mostrar esta ayuda"
    echo "  --db-only           Solo backup de base de datos"
    echo "  --config-only       Solo backup de configuraciones"
    echo "  --logs-only         Solo backup de logs"
    echo "  --verify            Solo verificar integridad de backups existentes"
    echo "  --cleanup           Solo limpiar backups antiguos"
    echo ""
    echo "Este script crea backups completos del stack VAVIR independiente"
    echo "incluyendo base de datos, Redis, configuraciones y logs."
}

# Verificar argumentos
case "${1:-}" in
    --help|-h)
        show_help
        exit 0
        ;;
    --db-only)
        log_info "Modo: Solo base de datos"
        create_backup_directories
        check_services
        backup_vavir_database
        verify_backup_integrity
        ;;
    --config-only)
        log_info "Modo: Solo configuraciones"
        create_backup_directories
        backup_configurations
        ;;
    --logs-only)
        log_info "Modo: Solo logs"
        create_backup_directories
        check_services
        backup_logs
        ;;
    --verify)
        log_info "Modo: Solo verificación"
        verify_backup_integrity
        ;;
    --cleanup)
        log_info "Modo: Solo limpieza"
        cleanup_old_backups
        ;;
    "")
        # Ejecución completa
        main
        ;;
    *)
        echo "Opción desconocida: $1"
        show_help
        exit 1
        ;;
esac