# 📦 Resumen Paquete VAVIR Control v2.0

## Información General

- **Archivo:** `vavir-control-completo-v2.0_20251102_224031.tar.gz`
- **Tamaño:** 60K (comprimido)
- **Fecha:** 2 de noviembre de 2025, 22:40:31 CET
- **SHA256:** `d6ae324b05ba6d308028604641616f0a97890f9be9a8a287b89faffff8af2d61`
- **Total archivos:** 83

## ✨ Novedades Versión 2.0 (vs v1.0 de Oct 30)

### Arquitectura Independiente Completa
✅ **Traefik independiente** - Puertos 9080/9443 (antes compartía Traefik con cocogum_central)  
✅ **Subdominio configurado** - `vavir.cocogum.org` (antes no tenía subdominio propio)  
✅ **Certificados SSL automáticos** - Let's Encrypt via ACME HTTP challenge  
✅ **Completamente separado** - Ya no depende de cocogum_central docker-compose  
✅ **Scripts automatizados** - Despliegue y backup con validaciones  
✅ **Documentación DNS actualizada** - Guía paso a paso para Contabo  
✅ **Prometheus incluido** - Puerto 9090 para monitoreo  
✅ **Redis para caché** - Verificaciones municipales cacheadas  

### Mejoras de Resiliencia
- Red Docker `vavir_network` completamente aislada
- Base de datos `vavir-db` independiente (PostgreSQL 17.5-alpine)
- Health checks configurados en todos los servicios
- Volúmenes persistentes para datos críticos

## 📂 Contenido Detallado

### 1. Docker Compose
```
docker-compose.vavir.yml - Stack completo con 7 servicios:
  - traefik-vavir (proxy reverso + SSL)
  - vavir-db (PostgreSQL independiente)
  - redis (caché verificaciones)
  - auth-service (puerto 9002)
  - vavir (puerto 9001)
  - vavir-gateway (Nginx API Gateway)
  - prometheus (puerto 9090)
```

### 2. Servicios Completos
```
services/
├── auth-service/        - Verificación CEP municipal
│   ├── app/
│   │   ├── core/       (config, security, database)
│   │   ├── api/        (auth endpoints, admin)
│   │   └── services/   (municipal_verification)
│   ├── Dockerfile
│   ├── requirements.txt
│   └── entrypoint.sh
│
├── vavir/              - Gestión valores virtuales
│   ├── app/
│   │   ├── models/     (transacciones, billeteras)
│   │   ├── services/   (lógica negocio)
│   │   └── api/        (endpoints REST)
│   ├── Dockerfile
│   └── requirements.txt
│
└── registro/           - Servicio registro empresas
    ├── app/
    │   ├── main.py
    │   ├── models.py
    │   ├── schemas.py
    │   └── db.py
    └── requirements.txt
```

### 3. Configuración
```
config/
├── nginx-vavir-gateway.conf  - Rate limiting, proxy pass
└── (prometheus-vavir.yml no incluido - crear según necesidad)
```

### 4. Scripts de Automatización
```
scripts/
├── vavir_deploy.sh      - Despliegue con verificación DNS
├── deploy_vavir.sh      - Despliegue alternativo
└── backup_vavir.sh      - Backup automático BD + configs
```

### 5. Documentación
```
docs/
├── ARQUITECTURA_VAVIR_INDEPENDIENTE.md  - Arquitectura completa
├── CONFIGURACION_DNS_VAVIR.md           - Guía DNS Contabo
├── MANUAL_DESPLIEGUE_VAVIR.md           - Manual paso a paso
└── VAVIR_INDEPENDIENTE_RESUMEN.md       - Resumen ejecutivo
```

### 6. Otros Archivos
```
.env.vavir.example    - Plantilla variables entorno
README.md             - Guía inicio rápido
checksums.md5         - Verificación integridad archivos
```

## 🚀 Flujo de Despliegue en Local

### Paso 1: Extraer Paquete
```bash
tar -xzf vavir-control-completo-v2.0_20251102_224031.tar.gz
cd vavir-control-completo-v2.0_20251102_224031/
```

### Paso 2: Configurar Entorno
```bash
# Copiar plantilla
cp .env.vavir.example .env

# Generar secretos (en tu máquina local)
python3 -c "import secrets;print(secrets.token_hex(64))"  # VAVIR_JWT_SECRET
python3 -c "import secrets;print(secrets.token_hex(64))"  # AUTH_JWT_SECRET  
python3 -c "import secrets;print(secrets.token_hex(32))"  # VAVIR_DB_PASSWORD

# Editar .env con tus secretos
nano .env
```

Variables críticas en `.env`:
- `VAVIR_DB_PASSWORD` - Password PostgreSQL VAVIR
- `VAVIR_JWT_SECRET` - Secret para tokens transacción
- `AUTH_JWT_SECRET` - Secret para auth service
- `COCOGUM_DB_PASSWORD` - Password lectura BD COCOGUM Central (certificación)
- `ACME_EMAIL` - Email para Let's Encrypt

### Paso 3: Configurar DNS (PRODUCCIÓN)
**Solo necesario si vas a desplegar en servidor con dominio**

En Contabo panel → DNS Management:
```
Tipo: A
Nombre: vavir
Valor: 167.86.87.60  (o tu IP servidor)
TTL: 3600
```

Verificar:
```bash
dig vavir.cocogum.org
# Debe responder con tu IP
```

### Paso 4: Crear Red Docker
```bash
# Si no existe la red 'web'
docker network create web
```

### Paso 5: Desplegar
```bash
# Opción A: Script automatizado
chmod +x scripts/vavir_deploy.sh
./scripts/vavir_deploy.sh

# Opción B: Manual
docker-compose -f docker-compose.vavir.yml up -d --build
```

### Paso 6: Verificar Health
```bash
# Ver logs
docker-compose -f docker-compose.vavir.yml logs -f

# Health checks
curl http://localhost:9001/health  # VAVIR Service
curl http://localhost:9002/health  # Auth Service

# Si tienes DNS configurado
curl https://vavir.cocogum.org:9443/health
```

## 🌐 URLs de Acceso

### En Local (sin DNS)
```
Auth API:  http://localhost:9002
VAVIR API: http://localhost:9001
Gateway:   http://localhost:9080
Traefik:   http://localhost:9080/dashboard/
Prometheus: http://localhost:9090
PostgreSQL: localhost:5433
Redis:     localhost:6380
```

### En Producción (con DNS configurado)
```
Principal:  https://vavir.cocogum.org:9443
Auth:       https://vavir.cocogum.org:9443/auth
API:        https://vavir.cocogum.org:9443/api
Health:     https://vavir.cocogum.org:9443/health
Prometheus: http://<ip-servidor>:9090
```

## 🔐 Seguridad Implementada

- ✅ Base de datos independiente con password
- ✅ Certificados SSL automáticos (Let's Encrypt)
- ✅ Verificación CEP con municipios (M2M)
- ✅ Rate limiting en Nginx Gateway
- ✅ JWT tokens con expiración (5min transacciones)
- ✅ Redis caché para reducir llamadas municipales
- ✅ Health checks en todos los servicios
- ✅ Logs estructurados para auditoría

## 📊 Arquitectura de Red

```
                 Internet
                    │
                    ↓
            Traefik (9080/9443)
         [vavir.cocogum.org]
                    │
        ┌───────────┴───────────┐
        ↓                       ↓
   Auth Service            VAVIR Service
   (puerto 9002)           (puerto 9001)
        │                       │
        └─────────┬─────────────┘
                  ↓
           Nginx Gateway
        [Rate Limiting]
                  │
        ┌─────────┴─────────┐
        ↓                   ↓
   PostgreSQL            Redis
   (puerto 5432)       (puerto 6379)
   [vavir-db]          [caché CEP]
```

**Red Docker:** `vavir_network` (aislada)  
**Red Externa:** `web` (solo Traefik para SSL)

## 🔧 Comandos Útiles

```bash
# Ver estado
docker-compose -f docker-compose.vavir.yml ps

# Ver logs específicos
docker-compose -f docker-compose.vavir.yml logs -f vavir
docker-compose -f docker-compose.vavir.yml logs -f auth-service

# Reiniciar servicio
docker-compose -f docker-compose.vavir.yml restart vavir

# Entrar a contenedor
docker-compose -f docker-compose.vavir.yml exec vavir bash

# Backup BD
docker-compose -f docker-compose.vavir.yml exec vavir-db \
  pg_dump -U vavir vavir_db > backup_$(date +%Y%m%d).sql

# Detener todo
docker-compose -f docker-compose.vavir.yml down

# Detener y eliminar volúmenes (CUIDADO: borra datos)
docker-compose -f docker-compose.vavir.yml down -v
```

## 🔍 Troubleshooting

### Error: "network web not found"
```bash
docker network create web
```

### Error: "port already in use"
```bash
# Cambiar puertos en docker-compose.vavir.yml
# O detener servicio que ocupa el puerto
docker ps | grep <puerto>
```

### Error: "DNS resolution failed"
```bash
# Verificar propagación DNS
dig vavir.cocogum.org

# Si no resuelve, editar /etc/hosts temporalmente
echo "167.86.87.60 vavir.cocogum.org" | sudo tee -a /etc/hosts
```

### Error: "Let's Encrypt certificate failed"
```bash
# Verificar que DNS apunte a IP correcta
# Verificar que puerto 80 esté abierto (HTTP challenge)
# Ver logs Traefik
docker-compose -f docker-compose.vavir.yml logs traefik-vavir
```

### BD no acepta conexiones
```bash
# Ver logs PostgreSQL
docker-compose -f docker-compose.vavir.yml logs vavir-db

# Verificar password en .env
grep VAVIR_DB_PASSWORD .env

# Reiniciar BD
docker-compose -f docker-compose.vavir.yml restart vavir-db
```

## 📈 Monitoreo

### Prometheus Queries Útiles
```promql
# Request rate
rate(http_requests_total[5m])

# Error rate
rate(http_requests_total{status=~"5.."}[5m])

# Latencia P95
histogram_quantile(0.95, http_request_duration_seconds_bucket)

# Transacciones VAVIR
vavir_transactions_total
```

### Health Checks
Todos los servicios exponen `/health`:
```bash
curl http://localhost:9001/health  # VAVIR
curl http://localhost:9002/health  # Auth
```

Respuesta esperada:
```json
{
  "status": "healthy",
  "service": "vavir",
  "timestamp": "2025-11-02T22:40:00Z",
  "version": "2.0"
}
```

## 📚 Documentación Adicional

Dentro del paquete encontrarás:

1. **`README.md`** - Inicio rápido (leer primero)
2. **`docs/CONFIGURACION_DNS_VAVIR.md`** - DNS Contabo paso a paso
3. **`docs/ARQUITECTURA_VAVIR_INDEPENDIENTE.md`** - Arquitectura detallada
4. **`docs/MANUAL_DESPLIEGUE_VAVIR.md`** - Manual completo
5. **`docs/VAVIR_INDEPENDIENTE_RESUMEN.md`** - Resumen ejecutivo

## 🎯 Diferencias Clave vs v1.0

| Aspecto | v1.0 (Oct 30) | v2.0 (Nov 2) |
|---------|---------------|---------------|
| Traefik | Compartido con Central | Independiente (9080/9443) |
| DNS | No configurado | vavir.cocogum.org |
| SSL | Manual | Automático (Let's Encrypt) |
| Red Docker | Compartida | Aislada (vavir_network) |
| Scripts | Básicos | Automatizados + validaciones |
| Docs DNS | No existía | Guía completa Contabo |
| Prometheus | No incluido | Incluido (puerto 9090) |
| Redis | No | Sí (caché CEP) |

## ✅ Checklist Post-Despliegue

- [ ] Todos los contenedores corriendo (`docker-compose ps`)
- [ ] Health checks respondiendo (`/health` en cada servicio)
- [ ] DNS resolviendo correctamente (`dig vavir.cocogum.org`)
- [ ] Certificados SSL generados (revisar logs Traefik)
- [ ] PostgreSQL aceptando conexiones
- [ ] Redis respondiendo
- [ ] Prometheus scrapeando métricas
- [ ] Auth Service verificando CEPs
- [ ] VAVIR Service procesando transacciones
- [ ] Backups configurados (scripts/backup_vavir.sh)

## 🆘 Soporte

Si encuentras problemas:

1. **Revisar logs:** `docker-compose -f docker-compose.vavir.yml logs`
2. **Verificar .env:** Todas las variables configuradas correctamente
3. **Consultar docs:** Ver archivos en `docs/`
4. **Health checks:** Confirmar que servicios responden
5. **DNS:** Verificar propagación con `dig`

## 📝 Notas Importantes

- **VAVIR es completamente independiente** de COCOGUM Central
- Solo se conecta a BD Central para **certificación de afiliados** (solo lectura)
- Puede funcionar incluso si Central está caído
- Base de datos `vavir-db` es independiente y persiste en volumen Docker
- Certificados SSL se renuevan automáticamente (Let's Encrypt)
- Backups recomendados: diarios de BD, semanales de configs

---

**Creado:** 2 de noviembre de 2025  
**Versión Paquete:** 2.0  
**Archivo:** `vavir-control-completo-v2.0_20251102_224031.tar.gz`  
**SHA256:** `d6ae324b05ba6d308028604641616f0a97890f9be9a8a287b89faffff8af2d61`
