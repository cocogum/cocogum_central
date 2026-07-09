# Manual de Despliegue - Stack VAVIR Independiente

## Preparación del Entorno

### 1. Verificar prerequisitos

```bash
# Verificar Docker y Docker Compose
docker --version
docker-compose --version

# Verificar puertos disponibles
netstat -tlnp | grep -E ':9001|:9002|:443|:6379'

# Verificar conectividad a COCOGUM Central DB
docker exec cocogum_central_db-1 pg_isready -U postgres
```

### 2. Configurar variables de entorno

```bash
# Copiar plantilla de configuración
cp .env.vavir.example .env.vavir

# Generar secrets seguros
echo "AUTH_JWT_SECRET=$(openssl rand -base64 32)" >> .env.vavir
echo "VAVIR_JWT_SECRET=$(openssl rand -base64 32)" >> .env.vavir
echo "VAVIR_DB_PASSWORD=$(openssl rand -base64 16)" >> .env.vavir

# Configurar acceso a DB COCOGUM Central
echo "COCOGUM_DB_PASSWORD=tu_password_cocogum" >> .env.vavir
```

### 3. Preparar certificados SSL

```bash
# Crear directorio para certificados
mkdir -p /home/cocogum_central/cocogum_central/certs

# Para desarrollo (certificados autofirmados)
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout certs/vavir.key \
  -out certs/vavir.crt \
  -subj "/CN=vavir.cocogum.org"

# Para producción (usar Certbot/Let's Encrypt)
# certbot certonly --standalone -d vavir.cocogum.org
```

## Despliegue Paso a Paso

### Paso 1: Validar configuración

```bash
# Verificar sintaxis del docker-compose
docker-compose -f docker-compose.vavir.yml config

# Verificar variables de entorno
source .env.vavir && env | grep -E 'VAVIR|AUTH|COCOGUM'
```

### Paso 2: Levantar servicios de infraestructura

```bash
# Crear redes necesarias
docker network create vavir_network || true
docker network create cocogum_central_internal || true

# Levantar base de datos y Redis primero
docker-compose -f docker-compose.vavir.yml up -d vavir-db redis

# Esperar que estén listos
sleep 10
docker-compose -f docker-compose.vavir.yml logs vavir-db
```

### Paso 3: Inicializar base de datos VAVIR

```bash
# Ejecutar migraciones iniciales
docker-compose -f docker-compose.vavir.yml exec vavir-db psql -U postgres -c "CREATE DATABASE vavir_db;"

# Verificar conexión
docker-compose -f docker-compose.vavir.yml exec vavir-db pg_isready -U postgres -d vavir_db
```

### Paso 4: Levantar Auth Service

```bash
# Levantar Auth Service
docker-compose -f docker-compose.vavir.yml up -d auth-service

# Verificar logs
docker-compose -f docker-compose.vavir.yml logs -f auth-service

# Test de health check
sleep 15
curl -f http://localhost:9002/health || echo "Auth Service no está listo aún"
```

### Paso 5: Levantar VAVIR Service

```bash
# Levantar VAVIR Service
docker-compose -f docker-compose.vavir.yml up -d vavir

# Verificar logs
docker-compose -f docker-compose.vavir.yml logs -f vavir

# Test de health check
sleep 15
curl -f http://localhost:9001/health || echo "VAVIR Service no está listo aún"
```

### Paso 6: Levantar API Gateway

```bash
# Levantar Nginx Gateway
docker-compose -f docker-compose.vavir.yml up -d vavir-gateway

# Verificar configuración de Nginx
docker-compose -f docker-compose.vavir.yml exec vavir-gateway nginx -t

# Test de conectividad
curl -k https://localhost/health
```

### Paso 7: Verificación completa del stack

```bash
# Ver estado de todos los servicios
docker-compose -f docker-compose.vavir.yml ps

# Verificar logs de todos los servicios
docker-compose -f docker-compose.vavir.yml logs --tail=50

# Test de conectividad completa
curl -k https://localhost/health
curl -k https://localhost/health/auth  
curl -k https://localhost/health/vavir
```

## Tests de Funcionalidad

### Test 1: Autenticación de empresa

```bash
# 1. Test login empresa EFAM
COMPANY_TOKEN=$(curl -s -X POST https://localhost/api/v1/auth/company/login \
  -H "Content-Type: application/json" \
  -d '{"company_id":"test-efam-001","company_type":"EFAM"}' \
  -k | jq -r '.access_token')

echo "Company Token: $COMPANY_TOKEN"

# Verificar que el token es válido
[[ $COMPANY_TOKEN != "null" ]] && echo "✅ Login empresa exitoso" || echo "❌ Login empresa falló"
```

### Test 2: Autorización de transacción

```bash
# 2. Autorizar transacción con código CEP
TRANSACTION_TOKEN=$(curl -s -X POST https://localhost/api/v1/auth/transaction/authorize \
  -H "Authorization: Bearer $COMPANY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "numero_afiliado": "12345-67890-123",
    "amount": 100.00,
    "transaction_type": "CREDIT"
  }' \
  -k | jq -r '.transaction_token')

echo "Transaction Token: $TRANSACTION_TOKEN"

# Verificar autorización
[[ $TRANSACTION_TOKEN != "null" ]] && echo "✅ Autorización exitosa" || echo "❌ Autorización falló"
```

### Test 3: Procesamiento de transacción VAVIR

```bash
# 3. Procesar transacción de crédito
TRANSACTION_RESULT=$(curl -s -X POST https://localhost/api/v1/transactions/credit \
  -H "Authorization: Bearer $TRANSACTION_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "to_account_id": "test-account-001",
    "amount": "100.00", 
    "description": "Test transaction",
    "numero_afiliado": "12345-67890-123"
  }' \
  -k)

echo "Transaction Result: $TRANSACTION_RESULT"

# Verificar resultado
echo $TRANSACTION_RESULT | jq -e '.success' > /dev/null && echo "✅ Transacción exitosa" || echo "❌ Transacción falló"
```

### Test 4: Verificación de balance

```bash
# 4. Consultar balance del afiliado
BALANCE_RESULT=$(curl -s https://localhost/api/v1/auth/affiliate/12345-67890-123/balance \
  -H "Authorization: Bearer $COMPANY_TOKEN" \
  -k)

echo "Balance Result: $BALANCE_RESULT"

# Verificar balance
echo $BALANCE_RESULT | jq -e '.balance' > /dev/null && echo "✅ Consulta balance exitosa" || echo "❌ Consulta balance falló"
```

## Monitoreo y Logs

### Ver logs en tiempo real

```bash
# Logs combinados de todos los servicios
docker-compose -f docker-compose.vavir.yml logs -f

# Logs específicos por servicio
docker-compose -f docker-compose.vavir.yml logs -f auth-service
docker-compose -f docker-compose.vavir.yml logs -f vavir
docker-compose -f docker-compose.vavir.yml logs -f vavir-gateway

# Filtrar logs por tipo
docker-compose -f docker-compose.vavir.yml logs auth-service | grep ERROR
docker-compose -f docker-compose.vavir.yml logs vavir | grep "transaction_completed"
```

### Monitoreo de métricas

```bash
# Estadísticas de contenedores
docker stats $(docker-compose -f docker-compose.vavir.yml ps -q)

# Conexiones a base de datos
docker-compose -f docker-compose.vavir.yml exec vavir-db psql -U postgres -c "SELECT datname, numbackends FROM pg_stat_database;"

# Estado de Redis
docker-compose -f docker-compose.vavir.yml exec redis redis-cli info stats
```

### Health checks automatizados

```bash
#!/bin/bash
# Script: check_vavir_health.sh

echo "🔍 Verificando salud del stack VAVIR..."

# Función para test de endpoint
test_endpoint() {
    local url=$1
    local name=$2
    
    if curl -f -s "$url" > /dev/null; then
        echo "✅ $name: Saludable"
        return 0
    else
        echo "❌ $name: No responde"
        return 1
    fi
}

# Tests de health
test_endpoint "https://localhost/health" "Stack completo"
test_endpoint "https://localhost/health/auth" "Auth Service"  
test_endpoint "https://localhost/health/vavir" "VAVIR Service"

# Test de base de datos
if docker-compose -f docker-compose.vavir.yml exec vavir-db pg_isready -U postgres -d vavir_db > /dev/null 2>&1; then
    echo "✅ Base de datos VAVIR: Saludable"
else
    echo "❌ Base de datos VAVIR: No disponible"
fi

# Test de Redis
if docker-compose -f docker-compose.vavir.yml exec redis redis-cli ping | grep -q PONG; then
    echo "✅ Redis: Saludable"
else
    echo "❌ Redis: No disponible"
fi

echo "🏁 Verificación completada"
```

## Troubleshooting Común

### Problema: Auth Service no puede conectar a COCOGUM DB

```bash
# Verificar conectividad de red
docker-compose -f docker-compose.vavir.yml exec auth-service ping cocogum_central_db-1

# Verificar credenciales
docker-compose -f docker-compose.vavir.yml exec auth-service env | grep COCOGUM_DB

# Test manual de conexión
docker-compose -f docker-compose.vavir.yml exec auth-service psql -h cocogum_central_db-1 -U postgres -d cocogum_central
```

### Problema: Certificados SSL

```bash
# Verificar certificados
openssl x509 -in certs/vavir.crt -text -noout

# Regenerar certificados autofirmados
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout certs/vavir.key \
  -out certs/vavir.crt \
  -subj "/CN=localhost"

# Reiniciar gateway con nuevos certificados
docker-compose -f docker-compose.vavir.yml restart vavir-gateway
```

### Problema: Puertos ocupados

```bash
# Verificar puertos en uso
netstat -tlnp | grep -E ':9001|:9002|:443|:6379'

# Matar procesos que usan los puertos
sudo fuser -k 443/tcp
sudo fuser -k 9001/tcp 
sudo fuser -k 9002/tcp

# Usar puertos alternativos (modificar docker-compose.vavir.yml)
```

### Problema: Verificación municipal falla

```bash
# Ver logs de verificación municipal
docker-compose -f docker-compose.vavir.yml logs auth-service | grep "municipal_verification"

# Test manual de endpoint municipal
curl -f "https://api.municipio.12345.cocogum.org/verify-affiliate/12345-67890-123"

# Verificar configuración de timeout
docker-compose -f docker-compose.vavir.yml exec auth-service env | grep MUNICIPAL_TIMEOUT
```

## Backup y Recuperación

### Backup automático

```bash
#!/bin/bash
# Script: backup_vavir.sh

BACKUP_DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/vavir"

mkdir -p $BACKUP_DIR

# Backup base de datos VAVIR
docker-compose -f docker-compose.vavir.yml exec vavir-db pg_dump -U postgres vavir_db > "$BACKUP_DIR/vavir_db_$BACKUP_DATE.sql"

# Backup datos de Redis
docker-compose -f docker-compose.vavir.yml exec redis redis-cli --rdb > "$BACKUP_DIR/redis_$BACKUP_DATE.rdb"

# Backup configuraciones
cp docker-compose.vavir.yml "$BACKUP_DIR/docker-compose_$BACKUP_DATE.yml"
cp .env.vavir "$BACKUP_DIR/env_$BACKUP_DATE.env"

echo "✅ Backup completado: $BACKUP_DATE"
```

### Restauración

```bash
#!/bin/bash
# Script: restore_vavir.sh

BACKUP_FILE=$1

if [[ -z "$BACKUP_FILE" ]]; then
    echo "Uso: $0 <archivo_backup.sql>"
    exit 1
fi

# Detener servicios
docker-compose -f docker-compose.vavir.yml stop vavir auth-service

# Restaurar base de datos
docker-compose -f docker-compose.vavir.yml exec vavir-db psql -U postgres -d vavir_db < "$BACKUP_FILE"

# Reiniciar servicios
docker-compose -f docker-compose.vavir.yml start vavir auth-service

echo "✅ Restauración completada"
```

## Comandos Útiles

```bash
# Restart completo del stack
docker-compose -f docker-compose.vavir.yml restart

# Rebuild y restart de un servicio específico
docker-compose -f docker-compose.vavir.yml up -d --build auth-service

# Ver recursos utilizados
docker-compose -f docker-compose.vavir.yml top

# Limpiar logs
docker-compose -f docker-compose.vavir.yml logs --no-log-prefix > /dev/null

# Escalar servicios (si es necesario)
docker-compose -f docker-compose.vavir.yml up -d --scale vavir=2

# Parar completamente el stack
docker-compose -f docker-compose.vavir.yml down

# Parar y eliminar volúmenes (¡CUIDADO!)
docker-compose -f docker-compose.vavir.yml down -v
```

Este manual debe seguirse paso a paso para garantizar un despliegue exitoso del stack VAVIR independiente.