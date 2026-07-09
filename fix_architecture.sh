#!/bin/bash
# Script para restaurar la arquitectura de 7 contenedores independientes
# Cada sistema (cocogum_central + 6 países) tiene su propio Traefik en puertos únicos

set -e

echo "=========================================================="
echo "🔧 ARQUITECTURA 7 CONTENEDORES INDEPENDIENTES"
echo "=========================================================="
echo ""

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Verificar que se ejecuta como root o con sudo
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}❌ Este script debe ejecutarse como root o con sudo${NC}"
   exit 1
fi

echo -e "${BLUE}📋 Arquitectura:${NC}"
echo "  1. cocogum_central (cocogum.org) - Traefik: 80/8443"
echo "  2. portal_colombia (cocogum.com.co) - Traefik: 81/8543"
echo "  3-7. portal_brasil/ecuador/venezuela/mexico/peru (futuro)"
echo ""

echo -e "${YELLOW}📋 PASO 1: Detener servicios existentes${NC}"
echo "---------------------------------------------------"
# Detener Nginx del host si está corriendo
if systemctl is-active --quiet nginx; then
    echo "Deteniendo Nginx del host..."
    systemctl stop nginx
fi

# Detener contenedores Docker existentes
cd /home/cocogum_central/cocogum_central
docker compose down 2>/dev/null || true

cd /home/cocogum_central/portal_colombia
docker compose down 2>/dev/null || true

echo -e "${GREEN}✅ Servicios detenidos${NC}"
echo ""

echo -e "${YELLOW}📋 PASO 2: Verificar puertos necesarios${NC}"
echo "---------------------------------------------------"
REQUIRED_PORTS="80 81 8443 8543"
for port in $REQUIRED_PORTS; do
    if netstat -tlnp | grep -q ":$port "; then
        echo -e "${RED}❌ Puerto $port está ocupado:${NC}"
        netstat -tlnp | grep ":$port "
        echo -e "${RED}⚠️  Este puerto debe estar libre para los Traefik independientes${NC}"
        exit 1
    else
        echo -e "${GREEN}✅ Puerto $port disponible${NC}"
    fi
done
echo ""

echo -e "${YELLOW}📋 PASO 3: Omitir Nginx frontal${NC}"
echo "---------------------------------------------------"
echo -e "${GREEN}✅ Nginx frontal deshabilitado para evitar conflicto con Traefik en puerto 80${NC}"
echo ""

echo -e "${YELLOW}📋 PASO 4: Levantar cocogum_central (con Traefik en 80/8443)${NC}"
echo "---------------------------------------------------"
cd /home/cocogum_central/cocogum_central
echo "Iniciando cocogum_central..."
docker compose up -d --build

echo "Esperando a que los servicios inicien..."
sleep 15

# Verificar que Traefik esté corriendo
if docker ps | grep -q "cocogum_central.*traefik"; then
    echo -e "${GREEN}✅ Traefik de cocogum_central corriendo en puertos 80/8443${NC}"
else
    echo -e "${RED}❌ Traefik de cocogum_central NO está corriendo${NC}"
    docker compose logs traefik
    exit 1
fi
echo ""

echo -e "${YELLOW}📋 PASO 5: Levantar portal_colombia (con Traefik en 81/8543)${NC}"
echo "---------------------------------------------------"
cd /home/cocogum_central/portal_colombia
echo "Iniciando portal_colombia..."
docker compose up -d --build

echo "Esperando a que los servicios inicien..."
sleep 15

# Verificar que Traefik esté corriendo
if docker ps | grep -q "portal_colombia.*traefik"; then
    echo -e "${GREEN}✅ Traefik de portal_colombia corriendo en puertos 81/8543${NC}"
else
    echo -e "${RED}❌ Traefik de portal_colombia NO está corriendo${NC}"
    docker compose logs traefik_colombia
    exit 1
fi
echo ""

echo -e "${YELLOW}📋 PASO 6: Mantener Nginx detenido${NC}"
echo "---------------------------------------------------"
if systemctl is-active --quiet nginx; then
    systemctl stop nginx
fi
echo -e "${GREEN}✅ Nginx frontal detenido (Traefik atiende directamente)${NC}"
echo ""

echo -e "${YELLOW}📋 PASO 7: Verificar conectividad${NC}"
echo "---------------------------------------------------"
echo "Probando cocogum.org..."
if curl -k -s -o /dev/null -w "%{http_code}" http://localhost:80 | grep -q "200\|301\|302"; then
    echo -e "${GREEN}✅ cocogum.org (Traefik interno) responde${NC}"
else
    echo -e "${YELLOW}⚠️  cocogum.org (Traefik interno) no responde aún${NC}"
fi

echo "Probando cocogum.com.co..."
if curl -k -s -o /dev/null -w "%{http_code}" http://localhost:81 | grep -q "200\|301\|302"; then
    echo -e "${GREEN}✅ cocogum.com.co (Traefik interno) responde${NC}"
else
    echo -e "${YELLOW}⚠️  cocogum.com.co (Traefik interno) no responde aún${NC}"
fi
echo ""

echo "=========================================================="
echo -e "${GREEN}✅ DESPLIEGUE COMPLETADO${NC}"
echo "=========================================================="
echo ""
echo -e "${BLUE}📊 ESTADO ACTUAL:${NC}"
echo "---------------------------------------------------"
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" | grep -E "cocogum|portal|traefik"
echo ""
echo -e "${BLUE}🌐 URLs de Acceso:${NC}"
echo "---------------------------------------------------"
echo "  🏛️  COCOGUM Central: http://cocogum.org (→ localhost:80)"
echo "  🇨🇴  Portal Colombia: http://cocogum.com.co (→ localhost:81)"
echo ""
echo -e "${BLUE}📝 Logs en tiempo real:${NC}"
echo "---------------------------------------------------"
echo "  cocogum_central: docker compose -f /home/cocogum_central/cocogum_central/docker-compose.yml logs -f"
echo "  portal_colombia: docker compose -f /home/cocogum_central/portal_colombia/docker-compose.yml logs -f"
echo ""
echo -e "${BLUE}⚠️  IMPORTANTE:${NC}"
echo "---------------------------------------------------"
echo "  - Cada contenedor tiene su propio Traefik en puertos únicos"
echo "  - Nginx frontal debe permanecer detenido para evitar conflicto en puerto 80"
echo "  - Los certificados SSL se gestionan con ACME en Traefik"
echo "  - Para agregar países: copiar estructura y asignar puertos únicos"
echo ""

