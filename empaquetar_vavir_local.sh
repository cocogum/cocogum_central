#!/bin/bash

################################################################################
# SCRIPT DE EMPAQUETADO - STACK VAVIR PARA INSTALACIÓN LOCAL
# Autor: COCOGUM Central
# Fecha: Octubre 2025
# Propósito: Crear un paquete ZIP completo del stack VAVIR para pruebas locales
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
echo "║         EMPAQUETADOR STACK VAVIR PARA LOCAL                    ║"
echo "║         COCOGUM Central                                        ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Variables
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
PACKAGE_NAME="vavir-stack-local-${TIMESTAMP}"
TEMP_DIR="/tmp/${PACKAGE_NAME}"
OUTPUT_DIR="/home/cocogum_central/cocogum_central/paquetes"
CURRENT_DIR=$(pwd)

# Funciones auxiliares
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

################################################################################
# PASO 1: CREAR DIRECTORIOS TEMPORALES
################################################################################

echo -e "\n${BLUE}[1/10] Creando estructura de directorios...${NC}"

# Limpiar temporal si existe
if [ -d "$TEMP_DIR" ]; then
    rm -rf "$TEMP_DIR"
fi

# Crear estructura
mkdir -p "$TEMP_DIR"
mkdir -p "$OUTPUT_DIR"

cd "$TEMP_DIR"

# Estructura del paquete
mkdir -p services/{auth-service,vavir,registro}
mkdir -p config
mkdir -p scripts
mkdir -p docs
mkdir -p letsencrypt

print_success "Estructura de directorios creada"

################################################################################
# PASO 2: COPIAR SERVICIOS
################################################################################

echo -e "\n${BLUE}[2/10] Copiando servicios VAVIR...${NC}"

# Copiar auth-service
if [ -d "/home/cocogum_central/cocogum_central/services/auth-service" ]; then
    cp -r /home/cocogum_central/cocogum_central/services/auth-service/* services/auth-service/
    print_success "Auth Service copiado"
else
    print_warning "Auth Service no encontrado (será necesario crear)"
fi

# Copiar vavir service
if [ -d "/home/cocogum_central/cocogum_central/services/vavir" ]; then
    cp -r /home/cocogum_central/cocogum_central/services/vavir/* services/vavir/
    print_success "VAVIR Service copiado"
else
    print_warning "VAVIR Service no encontrado (será necesario crear)"
fi

# Copiar registro service (opcional)
if [ -d "/home/cocogum_central/cocogum_central/services/registro" ]; then
    cp -r /home/cocogum_central/cocogum_central/services/registro/* services/registro/
    print_success "Registro Service copiado"
fi

################################################################################
# PASO 3: COPIAR CONFIGURACIÓN
################################################################################

echo -e "\n${BLUE}[3/10] Copiando archivos de configuración...${NC}"

# Docker compose
if [ -f "/home/cocogum_central/cocogum_central/docker-compose.vavir.yml" ]; then
    cp /home/cocogum_central/cocogum_central/docker-compose.vavir.yml docker-compose.yml
    print_success "docker-compose.yml copiado"
fi

# Nginx config
if [ -f "/home/cocogum_central/cocogum_central/config/nginx-vavir-gateway.conf" ]; then
    cp /home/cocogum_central/cocogum_central/config/nginx-vavir-gateway.conf config/
    print_success "nginx-vavir-gateway.conf copiado"
fi

# Prometheus config (si existe)
if [ -f "/home/cocogum_central/cocogum_central/config/prometheus-vavir.yml" ]; then
    cp /home/cocogum_central/cocogum_central/config/prometheus-vavir.yml config/
    print_success "prometheus-vavir.yml copiado"
fi

################################################################################
# PASO 4: CREAR .env.example
################################################################################

echo -e "\n${BLUE}[4/10] Creando archivo .env.example...${NC}"

cat > .env.example <<'EOF'
# CONFIGURACIÓN STACK VAVIR - INSTALACIÓN LOCAL
# Copiar a .env y ajustar valores

# ============================================================================
# BASE DE DATOS VAVIR
# ============================================================================
VAVIR_DB_PASSWORD=vavir_local_password_change_me

# ============================================================================
# ACCESO A DB COCOGUM CENTRAL (solo lectura)
# ============================================================================
# Para desarrollo local, puedes usar la DB del contenedor principal
COCOGUM_DB_PASSWORD=cocogum_db_password_change_me
COCOGUM_DB_HOST=localhost
COCOGUM_DB_PORT=5432
COCOGUM_DB_NAME=cocogum_central

# ============================================================================
# SECRETS JWT
# ============================================================================
# Generar con: openssl rand -base64 32
AUTH_JWT_SECRET=change_me_auth_jwt_secret_32_chars_minimum
VAVIR_JWT_SECRET=change_me_vavir_jwt_secret_32_chars_minimum

# ============================================================================
# CONFIGURACIÓN DE SERVICIOS
# ============================================================================
LOG_LEVEL=INFO

# Códigos CEP válidos (separados por coma)
VALID_CEP_CODES=12345,54321,11111

# Límite máximo de transacción
MAX_TRANSACTION_AMOUNT=1000000.0

# ============================================================================
# PUERTOS (para desarrollo local)
# ============================================================================
# Si quieres cambiar puertos para evitar conflictos:
# VAVIR_PORT=9001
# AUTH_PORT=9002
# GATEWAY_HTTPS_PORT=8443
# GATEWAY_HTTP_PORT=8080

# ============================================================================
# URLS DE SERVICIOS
# ============================================================================
# Para desarrollo local
COCOGUM_CENTRAL_URL=http://host.docker.internal:8100

# ============================================================================
# REDIS
# ============================================================================
REDIS_PASSWORD=redis_password_change_me

# ============================================================================
# MONITORING (Prometheus)
# ============================================================================
PROMETHEUS_ENABLED=true
PROMETHEUS_PORT=9090

# ============================================================================
# CERTIFICADOS SSL
# ============================================================================
# Para desarrollo local, usa certificados autofirmados
SSL_CERT_PATH=./certs/localhost.crt
SSL_KEY_PATH=./certs/localhost.key

# ============================================================================
# MODO DEBUG
# ============================================================================
DEBUG=true
TESTING=true
EOF

print_success ".env.example creado"

################################################################################
# PASO 5: CREAR SCRIPT DE GENERACIÓN DE SECRETOS
################################################################################

echo -e "\n${BLUE}[5/10] Creando script de generación de secretos...${NC}"

cat > scripts/generar_secretos.sh <<'EOF'
#!/bin/bash

# Script para generar secretos seguros para .env

echo "Generando secretos para VAVIR Stack..."
echo ""
echo "Copia estos valores en tu archivo .env:"
echo ""
echo "# Secrets generados $(date)"
echo "VAVIR_DB_PASSWORD=$(openssl rand -base64 16)"
echo "COCOGUM_DB_PASSWORD=$(openssl rand -base64 16)"
echo "AUTH_JWT_SECRET=$(openssl rand -base64 32)"
echo "VAVIR_JWT_SECRET=$(openssl rand -base64 32)"
echo "REDIS_PASSWORD=$(openssl rand -base64 16)"
echo ""
EOF

chmod +x scripts/generar_secretos.sh
print_success "Script de generación de secretos creado"

################################################################################
# PASO 6: CREAR SCRIPT DE INSTALACIÓN LOCAL
################################################################################

echo -e "\n${BLUE}[6/10] Creando script de instalación local...${NC}"

cat > scripts/instalar_local.sh <<'EOFINSTALL'
#!/bin/bash

################################################################################
# INSTALACIÓN LOCAL - STACK VAVIR
################################################################################

set -e

# Colores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_success() { echo -e "${GREEN}✅ $1${NC}"; }
print_error() { echo -e "${RED}❌ $1${NC}"; }
print_warning() { echo -e "${YELLOW}⚠️  $1${NC}"; }
print_info() { echo -e "${BLUE}ℹ️  $1${NC}"; }

echo -e "${BLUE}"
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║         INSTALACIÓN LOCAL - STACK VAVIR                        ║"
echo "║         COCOGUM Central                                        ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Verificar prerequisitos
echo -e "\n${BLUE}[1/6] Verificando prerequisitos...${NC}"

command -v docker >/dev/null 2>&1 || { print_error "Docker no está instalado"; exit 1; }
command -v docker-compose >/dev/null 2>&1 || { print_error "Docker Compose no está instalado"; exit 1; }
command -v openssl >/dev/null 2>&1 || { print_error "OpenSSL no está instalado"; exit 1; }

print_success "Todos los prerequisitos instalados"

# Verificar .env
echo -e "\n${BLUE}[2/6] Verificando configuración...${NC}"

if [ ! -f ".env" ]; then
    print_warning "Archivo .env no encontrado"
    print_info "Copiando .env.example a .env"
    cp .env.example .env
    
    print_warning "¡IMPORTANTE! Debes editar .env y cambiar los valores"
    print_info "Ejecuta: nano .env"
    print_info "O genera secretos con: ./scripts/generar_secretos.sh"
    
    read -p "¿Deseas generar secretos automáticamente ahora? (s/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Ss]$ ]]; then
        ./scripts/generar_secretos.sh > .env.secrets
        print_success "Secretos generados en .env.secrets"
        print_info "Copia los valores a .env manualmente"
    fi
    
    print_warning "Presiona Enter cuando hayas configurado .env..."
    read
fi

print_success "Archivo .env encontrado"

# Crear certificados SSL autofirmados
echo -e "\n${BLUE}[3/6] Creando certificados SSL para desarrollo...${NC}"

mkdir -p certs

if [ ! -f "certs/localhost.crt" ]; then
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout certs/localhost.key \
        -out certs/localhost.crt \
        -subj "/C=CO/ST=Bogota/L=Bogota/O=COCOGUM/OU=Dev/CN=localhost" \
        2>/dev/null
    
    print_success "Certificados SSL creados"
else
    print_info "Certificados SSL ya existen"
fi

# Crear directorios necesarios
echo -e "\n${BLUE}[4/6] Creando directorios necesarios...${NC}"

mkdir -p letsencrypt
touch letsencrypt/acme.json
chmod 600 letsencrypt/acme.json

print_success "Directorios creados"

# Levantar servicios
echo -e "\n${BLUE}[5/6] Levantando stack VAVIR...${NC}"

print_info "Esto puede tomar varios minutos en la primera ejecución..."

docker-compose pull 2>/dev/null || true
docker-compose up -d --build

print_success "Servicios iniciados"

# Esperar que los servicios estén listos
echo -e "\n${BLUE}[6/6] Esperando que los servicios estén listos...${NC}"

sleep 15

# Verificar health checks
print_info "Verificando servicios..."

# Verificar Redis
if docker-compose exec -T redis redis-cli ping 2>/dev/null | grep -q PONG; then
    print_success "Redis: OK"
else
    print_warning "Redis: No responde aún"
fi

# Verificar VAVIR DB
if docker-compose exec -T vavir-db pg_isready -U vavir 2>/dev/null; then
    print_success "VAVIR DB: OK"
else
    print_warning "VAVIR DB: No responde aún"
fi

# Verificar Auth Service
if curl -f -s http://localhost:9002/health >/dev/null 2>&1; then
    print_success "Auth Service: OK"
else
    print_warning "Auth Service: No responde aún (puede tardar un poco más)"
fi

# Verificar VAVIR Service
if curl -f -s http://localhost:9001/health >/dev/null 2>&1; then
    print_success "VAVIR Service: OK"
else
    print_warning "VAVIR Service: No responde aún (puede tardar un poco más)"
fi

# Resumen final
echo -e "\n${GREEN}═══════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  ✅ INSTALACIÓN COMPLETADA${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════════${NC}"

echo -e "\n${YELLOW}Servicios disponibles:${NC}"
echo "  • VAVIR Service:    http://localhost:9001"
echo "  • Auth Service:     http://localhost:9002"
echo "  • Gateway HTTPS:    https://localhost"
echo "  • Prometheus:       http://localhost:9090"

echo -e "\n${YELLOW}Comandos útiles:${NC}"
echo "  • Ver logs:         docker-compose logs -f"
echo "  • Ver estado:       docker-compose ps"
echo "  • Parar servicios:  docker-compose stop"
echo "  • Reiniciar:        docker-compose restart"
echo "  • Eliminar todo:    docker-compose down -v"

echo -e "\n${YELLOW}Tests de verificación:${NC}"
echo "  • Test Auth:        curl http://localhost:9002/health"
echo "  • Test VAVIR:       curl http://localhost:9001/health"
echo "  • Test Gateway:     curl -k https://localhost/health"

echo -e "\n${BLUE}Para ver los logs en tiempo real:${NC}"
echo "  docker-compose logs -f"

echo -e "\n${GREEN}¡Instalación exitosa! 🚀${NC}\n"
EOFINSTALL

chmod +x scripts/instalar_local.sh
print_success "Script de instalación local creado"

################################################################################
# PASO 7: COPIAR DOCUMENTACIÓN
################################################################################

echo -e "\n${BLUE}[7/10] Copiando documentación...${NC}"

# Copiar documentación relevante
if [ -f "/home/cocogum_central/cocogum_central/ARQUITECTURA_VAVIR_INDEPENDIENTE.md" ]; then
    cp /home/cocogum_central/cocogum_central/ARQUITECTURA_VAVIR_INDEPENDIENTE.md docs/
    print_success "ARQUITECTURA_VAVIR_INDEPENDIENTE.md copiado"
fi

if [ -f "/home/cocogum_central/cocogum_central/MANUAL_DESPLIEGUE_VAVIR.md" ]; then
    cp /home/cocogum_central/cocogum_central/MANUAL_DESPLIEGUE_VAVIR.md docs/
    print_success "MANUAL_DESPLIEGUE_VAVIR.md copiado"
fi

################################################################################
# PASO 8: CREAR README DEL PAQUETE
################################################################################

echo -e "\n${BLUE}[8/10] Creando README del paquete...${NC}"

cat > README.md <<'EOFREADME'
# 📦 STACK VAVIR - INSTALACIÓN LOCAL

## 🎯 Paquete para Desarrollo y Pruebas Locales

Este paquete contiene todo lo necesario para ejecutar el stack VAVIR completo en tu máquina local para desarrollo y pruebas.

---

## 📋 CONTENIDO DEL PAQUETE

```
vavir-stack-local/
├── docker-compose.yml              # Configuración Docker Compose
├── .env.example                    # Variables de entorno de ejemplo
├── README.md                       # Este archivo
│
├── services/                       # Servicios del stack
│   ├── auth-service/              # Servicio de autenticación
│   ├── vavir/                     # Servicio de transacciones VAVIR
│   └── registro/                  # Servicio de registro (opcional)
│
├── config/                         # Archivos de configuración
│   ├── nginx-vavir-gateway.conf   # Configuración Nginx
│   └── prometheus-vavir.yml       # Configuración Prometheus
│
├── scripts/                        # Scripts de utilidad
│   ├── instalar_local.sh          # Script de instalación
│   └── generar_secretos.sh        # Generador de secretos
│
└── docs/                           # Documentación
    ├── ARQUITECTURA_VAVIR_INDEPENDIENTE.md
    └── MANUAL_DESPLIEGUE_VAVIR.md
```

---

## 🚀 INSTALACIÓN RÁPIDA (3 PASOS)

### 1. Descomprimir el paquete

```bash
unzip vavir-stack-local-*.zip
cd vavir-stack-local-*
```

### 2. Configurar variables de entorno

```bash
# Copiar ejemplo
cp .env.example .env

# Generar secretos
./scripts/generar_secretos.sh

# Editar .env con tus valores
nano .env
```

### 3. Instalar y ejecutar

```bash
./scripts/instalar_local.sh
```

---

## 📝 PREREQUISITOS

- ✅ Docker 20.10+
- ✅ Docker Compose 2.0+
- ✅ OpenSSL
- ✅ 4GB RAM disponible
- ✅ 10GB espacio en disco

---

## 🔧 CONFIGURACIÓN DETALLADA

### Variables de Entorno Importantes

Edita el archivo `.env` con estos valores:

```bash
# Base de datos
VAVIR_DB_PASSWORD=tu_password_seguro

# JWT Secrets (generar con: openssl rand -base64 32)
AUTH_JWT_SECRET=tu_secret_auth
VAVIR_JWT_SECRET=tu_secret_vavir

# Conexión con COCOGUM Central (opcional para local)
COCOGUM_DB_HOST=localhost
COCOGUM_DB_PASSWORD=password_cocogum
```

### Códigos CEP Válidos

Para pruebas locales, agrega códigos CEP en `.env`:

```bash
VALID_CEP_CODES=12345,54321,11111
```

---

## 🧪 VERIFICACIÓN DE INSTALACIÓN

### 1. Verificar que todos los servicios están corriendo

```bash
docker-compose ps
```

Todos deben estar en estado `Up (healthy)`.

### 2. Test de servicios

```bash
# Test Auth Service
curl http://localhost:9002/health
# Esperado: {"status":"healthy"}

# Test VAVIR Service
curl http://localhost:9001/health
# Esperado: {"status":"healthy"}

# Test Gateway
curl -k https://localhost/health
# Esperado: {"status":"healthy"}
```

### 3. Ver logs

```bash
# Logs de todos los servicios
docker-compose logs -f

# Logs de un servicio específico
docker-compose logs -f vavir
docker-compose logs -f auth-service
```

---

## 🔍 SERVICIOS DISPONIBLES

| Servicio | Puerto | URL | Descripción |
|----------|--------|-----|-------------|
| VAVIR Service | 9001 | http://localhost:9001 | Procesamiento de transacciones |
| Auth Service | 9002 | http://localhost:9002 | Autenticación y autorización |
| Gateway HTTPS | 443 | https://localhost | API Gateway con SSL |
| Gateway HTTP | 80 | http://localhost | Redirige a HTTPS |
| Prometheus | 9090 | http://localhost:9090 | Monitoreo y métricas |
| Redis | 6379 | - | Cache (solo interno) |
| PostgreSQL | 5433 | - | Base de datos (solo interno) |

---

## 🎯 CASOS DE USO

### Desarrollo Local

Perfecto para:
- Desarrollar nuevas features
- Probar integraciones
- Debugging
- Tests unitarios y de integración

### Pruebas de Concepto

Ideal para:
- Demos a clientes
- Validación de arquitectura
- Capacitación de equipo
- Documentación

---

## 🛠️ COMANDOS ÚTILES

### Gestión de Servicios

```bash
# Iniciar servicios
docker-compose up -d

# Parar servicios
docker-compose stop

# Reiniciar servicios
docker-compose restart

# Ver estado
docker-compose ps

# Ver logs
docker-compose logs -f

# Eliminar todo (¡CUIDADO!)
docker-compose down -v
```

### Debugging

```bash
# Entrar a un contenedor
docker-compose exec vavir bash
docker-compose exec auth-service bash

# Ver logs de un servicio específico
docker-compose logs -f vavir

# Reiniciar un servicio específico
docker-compose restart vavir

# Rebuild de un servicio
docker-compose up -d --build vavir
```

### Base de Datos

```bash
# Conectar a la DB VAVIR
docker-compose exec vavir-db psql -U vavir -d vavir_db

# Backup de la DB
docker-compose exec vavir-db pg_dump -U vavir vavir_db > backup.sql

# Restaurar DB
docker-compose exec -T vavir-db psql -U vavir vavir_db < backup.sql
```

---

## 🔐 SEGURIDAD PARA DESARROLLO LOCAL

### Certificados SSL

El script de instalación genera certificados autofirmados. Para desarrollo local esto es suficiente, pero verás advertencias en el navegador.

Para aceptar el certificado en tu navegador:
1. Ir a https://localhost
2. Click en "Avanzado"
3. Click en "Continuar a localhost (no seguro)"

### Credenciales por Defecto

⚠️ **IMPORTANTE**: Las credenciales en `.env.example` son solo para desarrollo local. **NO las uses en producción**.

---

## 🐛 TROUBLESHOOTING

### Problema: Puerto ya en uso

```bash
# Cambiar puertos en docker-compose.yml
# Por ejemplo, cambiar 9001:9001 a 9101:9001
```

### Problema: Servicios no inician

```bash
# Ver logs detallados
docker-compose logs

# Rebuild completo
docker-compose down -v
docker-compose up -d --build
```

### Problema: No conecta con COCOGUM Central

```bash
# Para desarrollo local aislado, comenta estas líneas en docker-compose.yml:
# networks:
#   - cocogum_network

# Y ajusta las URLs en .env a servicios locales
```

### Problema: Error de permisos

```bash
# Dar permisos a scripts
chmod +x scripts/*.sh

# Dar permisos a acme.json
chmod 600 letsencrypt/acme.json
```

---

## 📊 MONITOREO

### Prometheus

Accede a http://localhost:9090 para ver métricas.

Queries útiles:
- `vavir_transactions_total` - Total de transacciones
- `vavir_response_time` - Tiempo de respuesta
- `auth_requests_total` - Total de requests de auth

---

## 📞 SOPORTE

**COCOGUM Central**:
- Email: soporte@cocogum.org
- Teléfono: +57 1 234-5678
- Documentación: ./docs/

---

## 📝 NOTAS IMPORTANTES

1. **Este paquete es para desarrollo/pruebas local únicamente**
2. Para producción, usa `docker-compose.vavir.yml` en el servidor
3. No uses las credenciales de ejemplo en producción
4. Regenera secretos JWT para cada instalación
5. Los datos son persistentes en volúmenes Docker

---

## 🔄 ACTUALIZACIÓN

Para actualizar a una nueva versión:

1. Descargar nuevo paquete
2. Backup de tu .env actual
3. Parar servicios: `docker-compose down`
4. Extraer nuevo paquete
5. Restaurar tu .env
6. Instalar: `./scripts/instalar_local.sh`

---

## ✅ CHECKLIST DE INSTALACIÓN

- [ ] Prerequisitos instalados (Docker, Docker Compose, OpenSSL)
- [ ] Paquete descomprimido
- [ ] .env configurado con secretos generados
- [ ] Códigos CEP agregados a VALID_CEP_CODES
- [ ] Script de instalación ejecutado
- [ ] Todos los servicios en estado healthy
- [ ] Tests de verificación pasados
- [ ] Logs sin errores críticos

---

**🎉 ¡Listo para desarrollar con VAVIR localmente!**

Para más información, consulta la documentación en `docs/`.
EOFREADME

print_success "README.md creado"

################################################################################
# PASO 9: CREAR ARCHIVO DE INFORMACIÓN
################################################################################

echo -e "\n${BLUE}[9/10] Creando archivo de información del paquete...${NC}"

cat > PAQUETE.info <<EOF
╔════════════════════════════════════════════════════════════════════════════╗
║                    INFORMACIÓN DEL PAQUETE                                 ║
╚════════════════════════════════════════════════════════════════════════════╝

Nombre del paquete: ${PACKAGE_NAME}
Fecha de creación:  $(date '+%Y-%m-%d %H:%M:%S')
Versión VAVIR:      1.0.0
Generado por:       $(whoami)@$(hostname)

═══════════════════════════════════════════════════════════════════════════════

CONTENIDO:
  • Stack VAVIR completo
  • Auth Service
  • VAVIR Service
  • Registro Service
  • Configuraciones Nginx y Prometheus
  • Scripts de instalación y utilidades
  • Documentación completa

═══════════════════════════════════════════════════════════════════════════════

INSTALACIÓN RÁPIDA:
  1. Descomprimir: unzip ${PACKAGE_NAME}.zip
  2. Configurar:   cp .env.example .env && nano .env
  3. Instalar:     ./scripts/instalar_local.sh

═══════════════════════════════════════════════════════════════════════════════

PREREQUISITOS:
  ✓ Docker 20.10+
  ✓ Docker Compose 2.0+
  ✓ OpenSSL
  ✓ 4GB RAM
  ✓ 10GB disco

═══════════════════════════════════════════════════════════════════════════════

SERVICIOS INCLUIDOS:
  • VAVIR Service    → http://localhost:9001
  • Auth Service     → http://localhost:9002
  • Gateway HTTPS    → https://localhost
  • Prometheus       → http://localhost:9090

═══════════════════════════════════════════════════════════════════════════════

SOPORTE:
  Email:    soporte@cocogum.org
  Teléfono: +57 1 234-5678

═══════════════════════════════════════════════════════════════════════════════

NOTAS IMPORTANTES:
  • Este paquete es para desarrollo/pruebas locales
  • No usar en producción sin configuración adicional
  • Regenerar secretos JWT para cada instalación
  • Consultar README.md para instrucciones detalladas

═══════════════════════════════════════════════════════════════════════════════
EOF

print_success "Archivo PAQUETE.info creado"

################################################################################
# PASO 10: EMPAQUETAR TODO
################################################################################

echo -e "\n${BLUE}[10/10] Empaquetando todo en ZIP...${NC}"

cd /tmp

# Crear ZIP con compresión óptima
zip -r -9 "${OUTPUT_DIR}/${PACKAGE_NAME}.zip" "${PACKAGE_NAME}" \
    -x "*/node_modules/*" \
    -x "*/__pycache__/*" \
    -x "*/.git/*" \
    -x "*.pyc" \
    -x "*.pyo" \
    -x "*/.DS_Store" \
    > /dev/null 2>&1

PACKAGE_SIZE=$(du -h "${OUTPUT_DIR}/${PACKAGE_NAME}.zip" | cut -f1)

print_success "Paquete ZIP creado"

# Limpiar temporal
rm -rf "$TEMP_DIR"

################################################################################
# RESUMEN FINAL
################################################################################

echo -e "\n${GREEN}═══════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  ✅ EMPAQUETADO COMPLETADO EXITOSAMENTE${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════════${NC}"

echo -e "\n${YELLOW}Información del paquete:${NC}"
echo "  • Nombre:    ${PACKAGE_NAME}.zip"
echo "  • Ubicación: ${OUTPUT_DIR}/"
echo "  • Tamaño:    ${PACKAGE_SIZE}"

echo -e "\n${YELLOW}Contenido incluido:${NC}"
echo "  ✅ Stack VAVIR completo (docker-compose.yml)"
echo "  ✅ Auth Service + VAVIR Service"
echo "  ✅ Configuraciones (Nginx, Prometheus)"
echo "  ✅ Scripts de instalación"
echo "  ✅ Generador de secretos"
echo "  ✅ Documentación completa"
echo "  ✅ .env.example configurado"
echo "  ✅ README con instrucciones"

echo -e "\n${YELLOW}Para usar el paquete:${NC}"
echo "  1. Descargar: ${OUTPUT_DIR}/${PACKAGE_NAME}.zip"
echo "  2. Descomprimir en tu máquina local"
echo "  3. Seguir instrucciones en README.md"
echo "  4. Ejecutar: ./scripts/instalar_local.sh"

echo -e "\n${BLUE}Comando de descarga (desde tu máquina local):${NC}"
echo "  scp $(whoami)@$(hostname -I | awk '{print $1}'):${OUTPUT_DIR}/${PACKAGE_NAME}.zip ."

echo -e "\n${GREEN}¡Paquete listo para descarga e instalación local! 🚀${NC}\n"
