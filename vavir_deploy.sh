#!/bin/bash

# Script de despliegue automatizado para VAVIR Independiente
# Subdominio: vavir.cocogum.org

set -e

echo "============================================"
echo "  DESPLIEGUE VAVIR INDEPENDIENTE"
echo "  Subdominio: vavir.cocogum.org"
echo "============================================"
echo ""

# Colores
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Verificar que estamos en el directorio correcto
if [ ! -f "docker-compose.vavir.yml" ]; then
    echo -e "${RED}Error: docker-compose.vavir.yml no encontrado${NC}"
    echo "Ejecuta este script desde el directorio cocogum_central"
    exit 1
fi

# Verificar variables de entorno
echo -e "${YELLOW}[1/6] Verificando variables de entorno...${NC}"
if [ -z "$VAVIR_DB_PASSWORD" ] || [ -z "$VAVIR_JWT_SECRET" ] || [ -z "$AUTH_JWT_SECRET" ]; then
    echo -e "${RED}Error: Faltan variables de entorno críticas${NC}"
    echo "Asegúrate de tener configuradas:"
    echo "  - VAVIR_DB_PASSWORD"
    echo "  - VAVIR_JWT_SECRET"
    echo "  - AUTH_JWT_SECRET"
    echo "  - ACME_EMAIL"
    exit 1
fi
echo -e "${GREEN}✓ Variables de entorno OK${NC}"
echo ""

# Verificar DNS
echo -e "${YELLOW}[2/6] Verificando DNS para vavir.cocogum.org...${NC}"
DNS_IP=$(dig +short vavir.cocogum.org | tail -n1)
SERVER_IP="167.86.87.60"

if [ -z "$DNS_IP" ]; then
    echo -e "${RED}⚠ ADVERTENCIA: DNS no resuelve todavía${NC}"
    echo "El DNS para vavir.cocogum.org aún no está propagado."
    echo "Traefik NO podrá obtener certificados SSL hasta que el DNS esté activo."
    read -p "¿Deseas continuar de todas formas? (y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Despliegue cancelado. Configura el DNS primero."
        exit 1
    fi
elif [ "$DNS_IP" != "$SERVER_IP" ]; then
    echo -e "${RED}⚠ ADVERTENCIA: DNS apunta a IP incorrecta${NC}"
    echo "DNS resuelve a: $DNS_IP"
    echo "IP del servidor: $SERVER_IP"
    read -p "¿Deseas continuar de todas formas? (y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
else
    echo -e "${GREEN}✓ DNS configurado correctamente: $DNS_IP${NC}"
fi
echo ""

# Crear red externa si no existe
echo -e "${YELLOW}[3/6] Verificando red 'web'...${NC}"
if ! docker network inspect web >/dev/null 2>&1; then
    echo "Creando red 'web'..."
    docker network create web
    echo -e "${GREEN}✓ Red 'web' creada${NC}"
else
    echo -e "${GREEN}✓ Red 'web' ya existe${NC}"
fi
echo ""

# Crear directorio para certificados
echo -e "${YELLOW}[4/6] Preparando directorios...${NC}"
mkdir -p vavir_letsencrypt
chmod 600 vavir_letsencrypt
echo -e "${GREEN}✓ Directorios preparados${NC}"
echo ""

# Detener servicios existentes (si hay)
echo -e "${YELLOW}[5/6] Deteniendo servicios VAVIR existentes (si los hay)...${NC}"
docker-compose -f docker-compose.vavir.yml down 2>/dev/null || true
echo -e "${GREEN}✓ Servicios detenidos${NC}"
echo ""

# Levantar servicios
echo -e "${YELLOW}[6/6] Levantando stack VAVIR...${NC}"
docker-compose -f docker-compose.vavir.yml up -d --build

echo ""
echo -e "${GREEN}============================================${NC}"
echo -e "${GREEN}  ✓ DESPLIEGUE COMPLETADO${NC}"
echo -e "${GREEN}============================================${NC}"
echo ""

# Esperar a que los servicios estén listos
echo "Esperando a que los servicios estén listos..."
sleep 10

# Mostrar estado
echo ""
echo "Estado de los contenedores:"
docker-compose -f docker-compose.vavir.yml ps

echo ""
echo -e "${GREEN}URLs de acceso:${NC}"
echo "  - HTTP:  http://vavir.cocogum.org:9080"
echo "  - HTTPS: https://vavir.cocogum.org:9443"
echo "  - Health: https://vavir.cocogum.org:9443/health"
echo ""

echo -e "${YELLOW}Comandos útiles:${NC}"
echo "  Ver logs:     docker-compose -f docker-compose.vavir.yml logs -f"
echo "  Ver estado:   docker-compose -f docker-compose.vavir.yml ps"
echo "  Detener:      docker-compose -f docker-compose.vavir.yml down"
echo "  Reiniciar:    docker-compose -f docker-compose.vavir.yml restart"
echo ""

# Verificar certificados SSL
if [ "$DNS_IP" == "$SERVER_IP" ]; then
    echo -e "${YELLOW}Monitoreando obtención de certificados SSL...${NC}"
    echo "Puedes seguir el progreso con:"
    echo "  docker-compose -f docker-compose.vavir.yml logs -f traefik-vavir | grep -i acme"
    echo ""
fi

echo -e "${GREEN}¡Despliegue exitoso!${NC}"
