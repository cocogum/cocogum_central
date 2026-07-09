#!/bin/bash

# Script para crear paquete VAVIR completo actualizado
# Incluye: Traefik, subdominio vavir.cocogum.org, scripts, documentación

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
PACKAGE_NAME="vavir-control-completo-v2.0_${TIMESTAMP}"
TEMP_DIR="/tmp/${PACKAGE_NAME}"

echo "=============================================="
echo "  Creando paquete VAVIR Control Completo"
echo "  Versión 2.0 - $(date)"
echo "=============================================="
echo ""

# Crear estructura temporal
mkdir -p "${TEMP_DIR}"/{services,config,scripts,docs}

# Copiar docker-compose.vavir.yml
echo "[1/8] Copiando docker-compose..."
cp docker-compose.vavir.yml "${TEMP_DIR}/"

# Copiar servicios completos
echo "[2/8] Copiando servicios (auth-service, vavir, registro)..."
cp -r services/auth-service "${TEMP_DIR}/services/" 2>/dev/null || echo "  ⚠ auth-service no encontrado"
cp -r services/vavir "${TEMP_DIR}/services/" 2>/dev/null || echo "  ⚠ vavir no encontrado"
cp -r services/registro "${TEMP_DIR}/services/" 2>/dev/null || echo "  ⚠ registro no encontrado"

# Copiar configuraciones
echo "[3/8] Copiando configuraciones..."
cp config/nginx-vavir-gateway.conf "${TEMP_DIR}/config/" 2>/dev/null || echo "  ⚠ nginx-vavir-gateway.conf no encontrado"
cp config/prometheus-vavir.yml "${TEMP_DIR}/config/" 2>/dev/null || echo "  ⚠ prometheus-vavir.yml no encontrado"

# Copiar scripts
echo "[4/8] Copiando scripts..."
cp vavir_deploy.sh "${TEMP_DIR}/scripts/"
cp deploy_vavir.sh "${TEMP_DIR}/scripts/" 2>/dev/null || true
cp backup_vavir.sh "${TEMP_DIR}/scripts/" 2>/dev/null || true

# Copiar documentación
echo "[5/8] Copiando documentación..."
cp VAVIR_INDEPENDIENTE_RESUMEN.md "${TEMP_DIR}/docs/"
cp CONFIGURACION_DNS_VAVIR.md "${TEMP_DIR}/docs/"
cp ARQUITECTURA_VAVIR_INDEPENDIENTE.md "${TEMP_DIR}/docs/" 2>/dev/null || true
cp MANUAL_DESPLIEGUE_VAVIR.md "${TEMP_DIR}/docs/" 2>/dev/null || true

# Crear .env.example para VAVIR
echo "[6/8] Creando .env.example..."
cat > "${TEMP_DIR}/.env.vavir.example" << 'ENV'
# ============================================
# VAVIR Control - Variables de Entorno
# ============================================

# Base de Datos VAVIR (independiente)
VAVIR_DB_PASSWORD=cambiar_por_password_seguro_64_caracteres

# JWT Secrets (generar con: python -c "import secrets;print(secrets.token_hex(64))")
VAVIR_JWT_SECRET=cambiar_por_token_128_caracteres
AUTH_JWT_SECRET=cambiar_por_token_128_caracteres

# Acceso a DB COCOGUM Central (solo lectura para certificación)
COCOGUM_DB_PASSWORD=password_db_cocogum_central

# Certificados SSL
ACME_EMAIL=admin@cocogum.org

# Configuración
LOG_LEVEL=INFO
MAX_TRANSACTION_AMOUNT=1000000.0
VALID_CEP_CODES=

# Redis
REDIS_URL=redis://redis:6379/1
ENV
chmod 644 "${TEMP_DIR}/.env.vavir.example"

# Crear README principal
echo "[7/8] Creando README..."
cat > "${TEMP_DIR}/README.md" << 'README'
# VAVIR Control - Sitio de Control Independiente v2.0

## 📦 Contenido del Paquete

Este paquete contiene todo lo necesario para desplegar el **sitio de control VAVIR** de forma completamente independiente con subdominio `vavir.cocogum.org`.

### Estructura:
```
vavir-control-completo-v2.0/
├── docker-compose.vavir.yml    # Stack completo con Traefik
├── .env.vavir.example          # Variables de entorno (configurar)
├── services/                   # Microservicios
│   ├── auth-service/          # Verificación CEP municipal
│   ├── vavir/                 # Gestión valores virtuales
│   └── registro/              # Servicio de registro
├── config/                     # Configuraciones Nginx/Prometheus
├── scripts/                    # Scripts de despliegue/backup
└── docs/                       # Documentación completa
```

## 🚀 Inicio Rápido

### 1. Extraer el paquete
```bash
tar -xzf vavir-control-completo-v2.0_*.tar.gz
cd vavir-control-completo-v2.0_*/
```

### 2. Configurar variables de entorno
```bash
cp .env.vavir.example .env
nano .env  # Editar con tus credenciales
```

**Generar secretos seguros:**
```bash
# VAVIR_JWT_SECRET y AUTH_JWT_SECRET (128 caracteres)
python3 -c "import secrets;print(secrets.token_hex(64))"

# VAVIR_DB_PASSWORD (64 caracteres)
python3 -c "import secrets;print(secrets.token_hex(32))"
```

### 3. Configurar DNS (IMPORTANTE)

**En el panel de Contabo (https://my.contabo.com):**
```
Tipo: A
Nombre: vavir
Valor: 167.86.87.60
TTL: 3600
```

Verificar propagación:
```bash
dig vavir.cocogum.org
# Debe responder: 167.86.87.60
```

### 4. Crear red Docker compartida
```bash
docker network create web
```

### 5. Desplegar VAVIR
```bash
# Opción A: Script automatizado
chmod +x scripts/vavir_deploy.sh
./scripts/vavir_deploy.sh

# Opción B: Manual
docker-compose -f docker-compose.vavir.yml up -d --build
```

## 🌐 URLs de Acceso

Una vez desplegado:

- **Principal:** https://vavir.cocogum.org:9443
- **Auth API:** https://vavir.cocogum.org:9443/auth
- **VAVIR API:** https://vavir.cocogum.org:9443/api
- **Health:** https://vavir.cocogum.org:9443/health
- **Prometheus:** http://<ip-servidor>:9090

## 📋 Servicios Incluidos

1. **Traefik** (puertos 9080/9443) - Proxy reverso + SSL automático
2. **VAVIR Gateway** (Nginx) - API Gateway interno
3. **Auth Service** (puerto 9002) - Verificación CEP municipal
4. **VAVIR Service** (puerto 9001) - Gestión valores virtuales
5. **PostgreSQL** - Base de datos independiente
6. **Redis** - Caché de verificaciones
7. **Prometheus** (puerto 9090) - Monitoreo

## 🔧 Comandos Útiles

```bash
# Ver logs
docker-compose -f docker-compose.vavir.yml logs -f

# Ver estado
docker-compose -f docker-compose.vavir.yml ps

# Reiniciar servicio específico
docker-compose -f docker-compose.vavir.yml restart vavir

# Detener todo
docker-compose -f docker-compose.vavir.yml down

# Backup de BD
docker-compose -f docker-compose.vavir.yml exec vavir-db pg_dump -U vavir vavir_db > backup.sql
```

## 📚 Documentación Completa

- `docs/VAVIR_INDEPENDIENTE_RESUMEN.md` - Resumen arquitectura
- `docs/CONFIGURACION_DNS_VAVIR.md` - Guía DNS paso a paso
- `docs/ARQUITECTURA_VAVIR_INDEPENDIENTE.md` - Arquitectura detallada
- `docs/MANUAL_DESPLIEGUE_VAVIR.md` - Manual completo

## 🔐 Seguridad

- ✅ Base de datos independiente
- ✅ Certificados SSL automáticos (Let's Encrypt)
- ✅ Verificación CEP con municipios
- ✅ Rate limiting en API Gateway
- ✅ Todas las comunicaciones cifradas

## 🆘 Soporte

Si encuentras problemas:

1. Verificar que el DNS esté propagado
2. Revisar logs: `docker-compose -f docker-compose.vavir.yml logs`
3. Verificar variables `.env`
4. Consultar documentación en `docs/`

---
**Versión:** 2.0  
**Fecha:** 2 de noviembre de 2025  
**Compatible con:** Docker 20+, Docker Compose 2.0+
README

# Crear checksums
echo "[8/8] Generando checksums..."
cd "${TEMP_DIR}"
find . -type f -exec md5sum {} \; > checksums.md5
cd - > /dev/null

# Comprimir
echo ""
echo "Comprimiendo paquete..."
cd /tmp
tar -czf "${PACKAGE_NAME}.tar.gz" "${PACKAGE_NAME}"
PACKAGE_SIZE=$(du -h "${PACKAGE_NAME}.tar.gz" | cut -f1)

# Mover al directorio actual
mv "${PACKAGE_NAME}.tar.gz" /home/cocogum_central/cocogum_central/
cd /home/cocogum_central/cocogum_central/

# Crear checksum del paquete
sha256sum "${PACKAGE_NAME}.tar.gz" > "${PACKAGE_NAME}.tar.gz.sha256"

# Crear archivo de información
cat > "${PACKAGE_NAME}.INFO.txt" << INFO
╔══════════════════════════════════════════════════════════════╗
║  PAQUETE: VAVIR Control Completo v2.0                        ║
║  Sitio de Control Independiente con Subdominio              ║
╚══════════════════════════════════════════════════════════════╝

📦 ARCHIVO: ${PACKAGE_NAME}.tar.gz
📊 TAMAÑO: ${PACKAGE_SIZE}
📅 FECHA: $(date '+%Y-%m-%d %H:%M:%S')
🔐 SHA256: $(cat ${PACKAGE_NAME}.tar.gz.sha256 | cut -d' ' -f1)

✨ NOVEDADES VERSIÓN 2.0:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Traefik independiente (puertos 9080/9443)
✅ Subdominio configurado: vavir.cocogum.org
✅ Certificados SSL automáticos (Let's Encrypt)
✅ Completamente separado de COCOGUM Central
✅ Scripts de despliegue automatizados
✅ Documentación DNS actualizada
✅ Incluye Prometheus para monitoreo
✅ Redis para caché de verificaciones

📂 CONTENIDO:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• docker-compose.vavir.yml (stack completo)
• .env.vavir.example (plantilla configuración)
• services/ (auth-service, vavir, registro)
• config/ (nginx, prometheus)
• scripts/ (deploy, backup)
• docs/ (documentación completa)
• README.md (guía inicio rápido)

🚀 INICIO RÁPIDO:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Extraer: tar -xzf ${PACKAGE_NAME}.tar.gz
2. Entrar:  cd ${PACKAGE_NAME}/
3. Configurar DNS en Contabo (vavir → 167.86.87.60)
4. Configurar .env
5. Desplegar: ./scripts/vavir_deploy.sh

🌐 URLs DESPUÉS DEL DESPLIEGUE:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Principal:  https://vavir.cocogum.org:9443
• Auth:       https://vavir.cocogum.org:9443/auth
• API:        https://vavir.cocogum.org:9443/api
• Health:     https://vavir.cocogum.org:9443/health
• Prometheus: http://<ip>:9090

📖 DOCUMENTACIÓN:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Ver README.md dentro del paquete para instrucciones completas.

INFO

# Limpiar directorio temporal
rm -rf "${TEMP_DIR}"

echo ""
echo "════════════════════════════════════════════"
echo "  ✓ PAQUETE CREADO EXITOSAMENTE"
echo "════════════════════════════════════════════"
echo ""
echo "📦 Archivo: ${PACKAGE_NAME}.tar.gz"
echo "📊 Tamaño:  ${PACKAGE_SIZE}"
echo "📍 Ubicación: $(pwd)/${PACKAGE_NAME}.tar.gz"
echo ""
echo "Archivos generados:"
ls -lh "${PACKAGE_NAME}"*
echo ""
echo "Para usar:"
echo "  1. Descargar: ${PACKAGE_NAME}.tar.gz"
echo "  2. Leer:      ${PACKAGE_NAME}.INFO.txt"
echo "  3. Verificar: sha256sum -c ${PACKAGE_NAME}.tar.gz.sha256"
echo ""
