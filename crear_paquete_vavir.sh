#!/bin/bash

# Script para crear paquete comprimido del Stack VAVIR Independiente
# Versión: 1.0
# Fecha: Octubre 2025

set -e

# Variables
PACKAGE_NAME="vavir-stack-independiente-v1.0"
PACKAGE_DATE=$(date +%Y%m%d_%H%M%S)
FULL_PACKAGE_NAME="${PACKAGE_NAME}_${PACKAGE_DATE}"
TEMP_DIR="/tmp/$FULL_PACKAGE_NAME"
FINAL_ARCHIVE="${FULL_PACKAGE_NAME}.tar.gz"

# Colores
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}CREANDO PAQUETE STACK VAVIR INDEPENDIENTE${NC}"
echo -e "${BLUE}========================================${NC}\n"

# Limpiar directorio temporal si existe
if [[ -d "$TEMP_DIR" ]]; then
    rm -rf "$TEMP_DIR"
fi

# Crear estructura del paquete
echo -e "${BLUE}[INFO]${NC} Creando estructura del paquete..."
mkdir -p "$TEMP_DIR"

# Copiar archivos del stack VAVIR
echo -e "${BLUE}[INFO]${NC} Copiando archivos del stack VAVIR..."

# Servicios VAVIR
cp -r services/ "$TEMP_DIR/"

# Configuraciones
mkdir -p "$TEMP_DIR/config"
cp config/nginx-vavir-gateway.conf "$TEMP_DIR/config/"

# Docker Compose y configuración
cp docker-compose.vavir.yml "$TEMP_DIR/"
cp .env.vavir "$TEMP_DIR/" 2>/dev/null || echo "# Archivo .env.vavir generado automáticamente" > "$TEMP_DIR/.env.vavir"

# Scripts automatizados
cp deploy_vavir.sh "$TEMP_DIR/"
cp backup_vavir.sh "$TEMP_DIR/"
cp check_system.sh "$TEMP_DIR/"

# Documentación
cp ARQUITECTURA_VAVIR_INDEPENDIENTE.md "$TEMP_DIR/"
cp MANUAL_DESPLIEGUE_VAVIR.md "$TEMP_DIR/"

# README específico para el paquete
cat > "$TEMP_DIR/README_PAQUETE_VAVIR.md" << 'EOF'
# Stack VAVIR Independiente - Paquete de Implementación

## 📦 Contenido del Paquete

Este paquete contiene todos los componentes necesarios para implementar el Stack VAVIR Independiente en su servidor local.

### 🛡️ Componentes Incluidos:

```
services/
├── auth-service/          # Servicio de autenticación + verificación CEP
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── core/
│   │   └── services/
│   ├── requirements.txt
│   └── Dockerfile
└── vavir/                 # Servicio de transacciones VAVIR
    ├── app/
    │   ├── main.py
    │   ├── api/
    │   ├── core/
    │   └── services/
    ├── requirements.txt
    └── Dockerfile

config/
└── nginx-vavir-gateway.conf    # Configuración API Gateway

docker-compose.vavir.yml        # Stack independiente
.env.vavir                      # Variables de entorno

Scripts automatizados:
├── deploy_vavir.sh            # Despliegue automatizado
├── backup_vavir.sh            # Backup automatizado
└── check_system.sh            # Verificación sistema

Documentación:
├── ARQUITECTURA_VAVIR_INDEPENDIENTE.md
├── MANUAL_DESPLIEGUE_VAVIR.md
└── README_PAQUETE_VAVIR.md (este archivo)
```

## 🚀 Instalación Rápida

### Paso 1: Extraer el paquete
```bash
tar -xzf vavir-stack-independiente-*.tar.gz
cd vavir-stack-independiente-*
```

### Paso 2: Configurar permisos
```bash
chmod +x *.sh
```

### Paso 3: Desplegar automáticamente
```bash
# Despliegue completo con tests
./deploy_vavir.sh

# O solo despliegue sin tests
./deploy_vavir.sh --no-tests
```

### Paso 4: Verificar funcionamiento
```bash
# Verificar estado completo
./check_system.sh --vavir-only

# Test rápido de endpoints
curl -k https://localhost/health
```

## ⚙️ Configuración Manual (Opcional)

Si prefiere configurar manualmente:

### 1. Configurar variables de entorno
```bash
# Editar archivo de configuración
nano .env.vavir

# Generar secrets seguros
openssl rand -base64 32  # Para AUTH_JWT_SECRET
openssl rand -base64 32  # Para VAVIR_JWT_SECRET
openssl rand -base64 16  # Para VAVIR_DB_PASSWORD
```

### 2. Crear certificados SSL
```bash
mkdir -p certs
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout certs/vavir.key \
  -out certs/vavir.crt \
  -subj "/CN=localhost"
```

### 3. Levantar servicios paso a paso
```bash
# Infraestructura
docker-compose -f docker-compose.vavir.yml up -d vavir-db redis

# Auth Service
docker-compose -f docker-compose.vavir.yml up -d auth-service

# VAVIR Service
docker-compose -f docker-compose.vavir.yml up -d vavir

# API Gateway
docker-compose -f docker-compose.vavir.yml up -d vavir-gateway
```

## 📋 Requisitos del Sistema

### Mínimos:
- **Docker**: 20.10+
- **Docker Compose**: 1.29+
- **RAM**: 2GB libres
- **Disco**: 5GB libres
- **Puertos**: 443, 9001, 9002, 6379 disponibles

### Recomendados:
- **RAM**: 4GB+
- **CPU**: 2 cores+
- **Disco**: SSD con 10GB+

## 🔧 Comandos Útiles

```bash
# Ver logs en tiempo real
docker-compose -f docker-compose.vavir.yml logs -f

# Reiniciar servicios
docker-compose -f docker-compose.vavir.yml restart

# Parar stack completo
docker-compose -f docker-compose.vavir.yml down

# Backup automático
./backup_vavir.sh

# Verificación completa
./check_system.sh
```

## 🌐 URLs de Acceso

Una vez desplegado:

- **API Gateway**: https://localhost/
- **Health Check**: https://localhost/health
- **Auth API**: https://localhost/api/v1/auth/
- **VAVIR API**: https://localhost/api/v1/transactions/

## 🛡️ Características de Seguridad

- ✅ **Autenticación empresarial** con JWT tokens
- ✅ **Verificación municipal** máquina-máquina con códigos CEP
- ✅ **API Gateway** con rate limiting y SSL
- ✅ **Base de datos independiente** con backup automático
- ✅ **Comunicación encriptada** entre todos los servicios

## 🏦 Flujo de Verificación Municipal

```
1. Empresa se autentica → Auth Service
2. Auth Service extrae código CEP del número afiliado
3. Verificación M2M con municipio: https://api.municipio.{CEP}.cocogum.org
4. Si válido: genera token de transacción temporal (5min)
5. VAVIR procesa únicamente con token verificado
6. Notifica completación al municipio
```

## 🆘 Troubleshooting

### Problema: Puertos ocupados
```bash
# Ver qué usa los puertos
netstat -tlnp | grep -E ':443|:9001|:9002'

# Cambiar puertos en docker-compose.vavir.yml si es necesario
```

### Problema: Certificados SSL
```bash
# Regenerar certificados autofirmados
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout certs/vavir.key \
  -out certs/vavir.crt \
  -subj "/CN=localhost"

# Reiniciar gateway
docker-compose -f docker-compose.vavir.yml restart vavir-gateway
```

### Problema: Auth Service no conecta a DB
```bash
# Verificar que COCOGUM Central DB esté corriendo
docker ps | grep cocogum_central_db

# Verificar red Docker
docker network ls | grep cocogum_central_internal
```

## 📞 Soporte

Para problemas o preguntas:

1. **Revisar logs**: `docker-compose -f docker-compose.vavir.yml logs`
2. **Ejecutar verificación**: `./check_system.sh --vavir-only`
3. **Consultar documentación**: `MANUAL_DESPLIEGUE_VAVIR.md`

## 🎯 Ventajas de esta Implementación

### ✅ **Resiliencia Total**
- VAVIR funciona independientemente de COCOGUM Central
- Múltiples puntos de falla eliminados
- Recuperación automática con Docker

### ✅ **Seguridad Bancaria**
- Verificación M2M estándar con municipios
- Tokens temporales específicos por transacción
- Auditoría completa de todas las operaciones

### ✅ **Facilidad Operativa**
- Despliegue automatizado con un comando
- Backup automático programable
- Monitoreo integrado con health checks

---

**El Stack VAVIR Independiente garantiza continuidad operativa 24/7 incluso ante ataques dirigidos a COCOGUM Central.** 🛡️✨
EOF

# Crear script de instalación rápida
cat > "$TEMP_DIR/instalar.sh" << 'EOF'
#!/bin/bash

# Script de Instalación Rápida - Stack VAVIR Independiente

set -e

# Colores
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${BLUE}================================================${NC}"
echo -e "${BLUE}INSTALACIÓN RÁPIDA - STACK VAVIR INDEPENDIENTE${NC}"
echo -e "${BLUE}================================================${NC}\n"

# Verificar requisitos
echo -e "${BLUE}[INFO]${NC} Verificando requisitos..."

if ! command -v docker &> /dev/null; then
    echo -e "${RED}[ERROR]${NC} Docker no está instalado"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}[ERROR]${NC} Docker Compose no está instalado"
    exit 1
fi

echo -e "${GREEN}[OK]${NC} Docker y Docker Compose disponibles"

# Configurar permisos
echo -e "${BLUE}[INFO]${NC} Configurando permisos..."
chmod +x *.sh

# Ejecutar despliegue automatizado
echo -e "${BLUE}[INFO]${NC} Iniciando despliegue automatizado..."
./deploy_vavir.sh

echo -e "\n${GREEN}================================================${NC}"
echo -e "${GREEN}INSTALACIÓN COMPLETADA${NC}"
echo -e "${GREEN}================================================${NC}"

echo -e "\n${BLUE}URLs de acceso:${NC}"
echo -e "  🌐 VAVIR Gateway: https://localhost/"
echo -e "  📊 Health Check:  https://localhost/health"

echo -e "\n${BLUE}Comandos útiles:${NC}"
echo -e "  📋 Verificar:     ./check_system.sh --vavir-only"
echo -e "  📁 Logs:          docker-compose -f docker-compose.vavir.yml logs -f"
echo -e "  💾 Backup:        ./backup_vavir.sh"
echo -e "  🛑 Parar:         docker-compose -f docker-compose.vavir.yml down"

echo -e "\n${YELLOW}¡Stack VAVIR Independiente listo para usar!${NC} 🛡️✨"
EOF

chmod +x "$TEMP_DIR/instalar.sh"

# Crear archivo de checksums
echo -e "${BLUE}[INFO]${NC} Generando checksums..."
cd "$TEMP_DIR"
find . -type f -exec md5sum {} \; > checksums.md5
cd - > /dev/null

echo -e "${GREEN}[OK]${NC} Archivos copiados al paquete"

# Crear el archivo comprimido
echo -e "${BLUE}[INFO]${NC} Comprimiendo paquete..."
tar -czf "$FINAL_ARCHIVE" -C "/tmp" "$FULL_PACKAGE_NAME"

# Calcular tamaño y checksum del paquete final
PACKAGE_SIZE=$(du -h "$FINAL_ARCHIVE" | cut -f1)
PACKAGE_CHECKSUM=$(md5sum "$FINAL_ARCHIVE" | cut -d' ' -f1)

# Limpiar directorio temporal
rm -rf "$TEMP_DIR"

# Crear archivo de información del paquete
cat > "${FINAL_ARCHIVE}.info" << EOF
# Información del Paquete VAVIR Stack Independiente

## Detalles del Paquete
- **Nombre**: $FINAL_ARCHIVE
- **Tamaño**: $PACKAGE_SIZE
- **Fecha**: $(date)
- **Checksum MD5**: $PACKAGE_CHECKSUM

## Instalación Rápida
\`\`\`bash
# 1. Extraer paquete
tar -xzf $FINAL_ARCHIVE
cd $FULL_PACKAGE_NAME

# 2. Instalación automática
./instalar.sh

# 3. Verificar funcionamiento
./check_system.sh --vavir-only
\`\`\`

## Contenido
- Services: Auth Service + VAVIR Service
- Config: API Gateway Nginx
- Docker: docker-compose.vavir.yml independiente
- Scripts: Despliegue, backup y verificación automatizados
- Docs: Arquitectura y manuales completos

## Verificación de Integridad
\`\`\`bash
# Verificar checksum del paquete
echo "$PACKAGE_CHECKSUM  $FINAL_ARCHIVE" | md5sum -c

# Verificar archivos internos (después de extraer)
cd $FULL_PACKAGE_NAME
md5sum -c checksums.md5
\`\`\`
EOF

echo -e "\n${GREEN}========================================${NC}"
echo -e "${GREEN}PAQUETE CREADO EXITOSAMENTE${NC}"
echo -e "${GREEN}========================================${NC}"

echo -e "\n${BLUE}Archivo:${NC} $FINAL_ARCHIVE"
echo -e "${BLUE}Tamaño:${NC} $PACKAGE_SIZE"
echo -e "${BLUE}Checksum:${NC} $PACKAGE_CHECKSUM"

echo -e "\n${BLUE}Archivos generados:${NC}"
echo -e "  📦 $FINAL_ARCHIVE"
echo -e "  📄 ${FINAL_ARCHIVE}.info"

echo -e "\n${YELLOW}Para descargar e implementar:${NC}"
echo -e "1. Descargar: $FINAL_ARCHIVE"
echo -e "2. Extraer: tar -xzf $FINAL_ARCHIVE"
echo -e "3. Instalar: cd $FULL_PACKAGE_NAME && ./instalar.sh"

echo -e "\n${GREEN}¡Paquete listo para implementación en servidor local!${NC} 🚀"