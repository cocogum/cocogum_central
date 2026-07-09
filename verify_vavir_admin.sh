#!/bin/bash
# Script de verificación del sistema VAVIR Admin

set -e

echo "🔍 Verificando Sistema VAVIR Admin"
echo "=================================="
echo ""

# Colores
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # Sin color

# Variables
VAVIR_URL="http://localhost:9001"
ADMIN_USER="${VAVIR_ADMIN_USER:-admin}"
ADMIN_PASS="${VAVIR_ADMIN_PASSWORD:-changeme_vavir_2025}"

# 1. Verificar servicios Docker
echo "1️⃣  Verificando servicios Docker..."
if docker-compose -f docker-compose.vavir.yml ps | grep -q "vavir.*Up"; then
    echo -e "${GREEN}✓${NC} Servicio VAVIR corriendo"
else
    echo -e "${RED}✗${NC} Servicio VAVIR NO está corriendo"
    echo "   Ejecutar: docker-compose -f docker-compose.vavir.yml up -d"
    exit 1
fi

if docker-compose -f docker-compose.vavir.yml ps | grep -q "vavir-db.*Up"; then
    echo -e "${GREEN}✓${NC} Base de datos VAVIR corriendo"
else
    echo -e "${RED}✗${NC} Base de datos VAVIR NO está corriendo"
    exit 1
fi

echo ""

# 2. Health checks
echo "2️⃣  Verificando health endpoints..."
if curl -s -f "$VAVIR_URL/health" > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Health endpoint responde"
else
    echo -e "${RED}✗${NC} Health endpoint NO responde"
    exit 1
fi

if curl -s -f "$VAVIR_URL/health/db" > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Database health OK"
else
    echo -e "${RED}✗${NC} Database health FAIL"
fi

echo ""

# 3. Test login admin
echo "3️⃣  Probando login admin..."
LOGIN_RESPONSE=$(curl -s -X POST "$VAVIR_URL/api/v1/auth/admin/login" \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"$ADMIN_USER\",\"password\":\"$ADMIN_PASS\"}" 2>/dev/null)

if echo "$LOGIN_RESPONSE" | jq -e '.access_token' > /dev/null 2>&1; then
    TOKEN=$(echo "$LOGIN_RESPONSE" | jq -r '.access_token')
    echo -e "${GREEN}✓${NC} Login admin exitoso"
    echo "   Token obtenido: ${TOKEN:0:30}..."
else
    echo -e "${RED}✗${NC} Login admin FALLÓ"
    echo "   Respuesta: $LOGIN_RESPONSE"
    echo ""
    echo -e "${YELLOW}⚠${NC}  Verificar variables de entorno:"
    echo "   VAVIR_ADMIN_USER=$ADMIN_USER"
    echo "   VAVIR_ADMIN_PASSWORD_HASH debe coincidir con:"
    python3 -c "import hashlib; print('   ' + hashlib.sha256('$ADMIN_PASS'.encode()).hexdigest())"
    exit 1
fi

echo ""

# 4. Test endpoints admin
echo "4️⃣  Verificando endpoints admin..."

# Stats
if curl -s -f -H "Authorization: Bearer $TOKEN" "$VAVIR_URL/api/v1/admin/stats" > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} GET /admin/stats"
else
    echo -e "${RED}✗${NC} GET /admin/stats FAIL"
fi

# Transactions recent
if curl -s -f -H "Authorization: Bearer $TOKEN" "$VAVIR_URL/api/v1/admin/transactions/recent" > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} GET /admin/transactions/recent"
else
    echo -e "${RED}✗${NC} GET /admin/transactions/recent FAIL"
fi

# Pending payments
if curl -s -f -H "Authorization: Bearer $TOKEN" "$VAVIR_URL/api/v1/admin/payments/pending" > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} GET /admin/payments/pending"
else
    echo -e "${RED}✗${NC} GET /admin/payments/pending FAIL"
fi

echo ""

# 5. Test creación de cuenta (si no existe)
echo "5️⃣  Probando creación de cuenta de prueba..."
TEST_AFFILIATE="99999-88888-999"

ACCOUNT_RESPONSE=$(curl -s -X POST "$VAVIR_URL/api/v1/admin/accounts/create" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"affiliate_number\":\"$TEST_AFFILIATE\",\"initial_balance\":1000.00}" 2>/dev/null)

if echo "$ACCOUNT_RESPONSE" | jq -e '.success' > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Cuenta creada exitosamente"
    ACCOUNT_ID=$(echo "$ACCOUNT_RESPONSE" | jq -r '.account_id')
    echo "   Account ID: $ACCOUNT_ID"
elif echo "$ACCOUNT_RESPONSE" | grep -q "already exists"; then
    echo -e "${YELLOW}⚠${NC}  Cuenta ya existe (OK)"
    # Buscar cuenta existente
    SEARCH_RESPONSE=$(curl -s -H "Authorization: Bearer $TOKEN" \
      "$VAVIR_URL/api/v1/admin/accounts/search/by-affiliate?affiliate_number=$TEST_AFFILIATE")
    ACCOUNT_ID=$(echo "$SEARCH_RESPONSE" | jq -r '.id')
else
    echo -e "${RED}✗${NC} Error creando cuenta"
    echo "   Respuesta: $ACCOUNT_RESPONSE"
fi

echo ""

# 6. Verificar documentación interactiva
echo "6️⃣  Verificando documentación interactiva..."
if curl -s -f "$VAVIR_URL/docs" > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Swagger UI disponible en: $VAVIR_URL/docs"
else
    echo -e "${RED}✗${NC} Swagger UI NO disponible"
fi

if curl -s -f "$VAVIR_URL/redoc" > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} ReDoc disponible en: $VAVIR_URL/redoc"
else
    echo -e "${RED}✗${NC} ReDoc NO disponible"
fi

echo ""
echo "=================================="
echo -e "${GREEN}✅ Verificación completada${NC}"
echo ""
echo "📚 Recursos disponibles:"
echo "   - Swagger UI: $VAVIR_URL/docs"
echo "   - ReDoc: $VAVIR_URL/redoc"
echo "   - Health: $VAVIR_URL/health"
echo ""
echo "🔑 Token admin (válido 8 horas):"
echo "   export VAVIR_TOKEN=\"$TOKEN\""
echo ""
echo "📖 Ver documentación completa en:"
echo "   cat VAVIR_ADMIN_COMPLETO.md"
echo ""
