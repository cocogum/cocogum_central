# COCOGUM Central + VAVIR Independiente

![CI](https://github.com/cocogum/cocogum_central/actions/workflows/ci.yml/badge.svg)

**Plataforma central (Django + DRF)** para coordinar portales y servicios satélite, con **sistema VAVIR completamente independiente** para garantizar resiliencia operativa ante ataques.

## 🏛️ COCOGUM Central
Núcleo de autoridad para certificación, administración y portales país.

## 🛡️ VAVIR Independiente  
Sistema crítico de valores virtuales que funciona autónomamente con verificación municipal CEP.

> ⚠️ **IMPORTANTE**: VAVIR opera independientemente de COCOGUM Central para garantizar continuidad operativa 24/7.

## Características

### 🏛️ COCOGUM Central
- **Django 5 + DRF**: API REST completa
- **Admin personalizado**: Branding y funcionalidades específicas
- **Autenticación híbrida**: Tokens internos + JWT service-to-service
- **Traefik**: Proxy reverso con HTTPS/Let's Encrypt automático
- **Documentación**: Guías completas en `ayudas/`

### 🛡️ VAVIR Independiente (NUEVO)
- **Auth Service**: Verificación municipal con códigos CEP
- **VAVIR Service**: Procesamiento de transacciones resiliente
- **API Gateway**: Nginx con SSL, rate limiting y seguridad
- **Base de datos independiente**: PostgreSQL + Redis propios
- **Verificación M2M**: Comunicación máquina-máquina con municipios
- **Despliegue independiente**: Stack completamente separado

## Estructura del Proyecto

### 🏛️ COCOGUM Central
```
central/                    # settings/urls activos Django
core/                      # vistas y lógica base
api/                       # endpoints DRF
adminsite/                 # registro y acciones admin
ayudas/                    # documentación interna
services/registro/         # microservicio registro (FastAPI)
```

### 🛡️ VAVIR Independiente
```
services/auth-service/     # Autenticación empresas + verificación CEP
services/vavir/           # Procesamiento transacciones VAVIR
config/                   # Configuración API Gateway
docker-compose.vavir.yml  # Stack independiente
.env.vavir               # Variables entorno VAVIR
```

### 📚 Documentación VAVIR
```
ARQUITECTURA_VAVIR_INDEPENDIENTE.md    # Arquitectura completa
MANUAL_DESPLIEGUE_VAVIR.md            # Guía paso a paso
deploy_vavir.sh                       # Script automatizado
backup_vavir.sh                       # Backup automatizado
```

## Requisitos
- Docker / Docker Compose
- (Opcional) Python local si quieres ejecutar comandos fuera de contenedor

## Inicio Rápido

### 🏛️ COCOGUM Central (desarrollo local)
```bash
# Levantar stack principal
docker compose -f docker-compose.local.yml up --build -d

# Ejecutar migraciones
docker compose -f docker-compose.local.yml exec app python manage.py migrate

# Crear superusuario
docker compose -f docker-compose.local.yml exec app python manage.py createsuperuser
```
**Acceso**: http://localhost:8000/

### 🛡️ VAVIR Independiente (despliegue automatizado)
```bash
# Despliegue completo automatizado
./deploy_vavir.sh

# Solo tests (sin desplegar)
./deploy_vavir.sh --test-only

# Ver logs en tiempo real
docker-compose -f docker-compose.vavir.yml logs -f
```
**Acceso**: https://localhost/ (VAVIR Gateway)

### 📋 Verificación rápida
```bash
# Health check COCOGUM Central
curl http://localhost:8000/api/health/

# Health check VAVIR
curl -k https://localhost/health
```

## Despliegue producción (resumen)
1. Crear red proxy compartida (si no existe): `docker network create proxy`
2. Completar `.env` con dominios y secretos reales.
3. Levantar stack: `docker compose -f docker-compose.prod.yml up -d --build`
4. Verificar certificados HTTPS (Traefik + Let's Encrypt).

## Variables de entorno clave
- `DJANGO_SECRET_KEY` (obligatoria en prod)
- `INTERNAL_SHARED_TOKEN` (endpoints internos)
- `POSTGRES_*` (credenciales DB)
- `ACME_EMAIL` (Let's Encrypt)
- `DOMAIN` (para reglas Traefik prod)

Ejemplos en: `.env.example` y `.env.production.example`.

## Seguridad
Componentes implementados:
- Cabeceras endurecidas vía Traefik (`docker-compose.prod.yml`): HSTS, Referrer-Policy, Permissions-Policy, CSP restrictiva, X-Frame-Options (frameDeny), nosniff.
- Forzado HTTPS (`FORCE_HTTPS=True`) y cookies seguras + SameSite.
- Validación de `SECRET_KEY` en producción (error si insegura).
- Análisis estático Bandit y auditoría de dependencias (pip-audit) en CI.
- Plan de mitigación de alertas: `ayudas/plan_mitigacion_alertas.md`.
- Monitoreo básico / health scripts: `scripts/health_check.sh` y `ayudas/health_monitoring.md`.
- Guía de secretos: `ayudas/secrets.md`.
 - JWT service-to-service: `ayudas/jwt_service.md`.

Próximas mejoras (ver issues / roadmap): endpoint `/health/` JSON, métricas Prometheus, rotación automática de tokens.

## Flujo de contribución
1. Crear rama feature: `git checkout -b feature/nombre`
2. Commit atómico y descriptivo.
3. Pull Request / Merge.

## Arquitectura y Resiliencia

### 🔄 Flujo de Verificación Municipal
```
1. Empresa se autentica → Auth Service
2. Auth Service extrae código CEP del número afiliado
3. Verificación M2M con municipio correspondiente  
4. Solo si válido: genera token de transacción
5. VAVIR procesa únicamente con token verificado
```

### 🛡️ Resiliencia ante Ataques
- **Si COCOGUM Central falla**: VAVIR continúa funcionando independientemente
- **Si Auth Service falla**: Restart automático con Docker, datos en Redis
- **Si municipio específico falla**: Solo afecta ese municipio, otros continúan
- **Backup automático**: Datos críticos respaldados diariamente

## 📖 Documentación Completa

### Arquitectura VAVIR
- **📘 `ARQUITECTURA_VAVIR_INDEPENDIENTE.md`**: Diseño completo del sistema
- **📗 `MANUAL_DESPLIEGUE_VAVIR.md`**: Guía detallada de despliegue
- **📙 `ayudas/jwt_service.md`**: Autenticación JWT inter-servicios

### Scripts Automatizados
- **🚀 `deploy_vavir.sh`**: Despliegue completo con tests
- **💾 `backup_vavir.sh`**: Backup automático programable
- **🔍 Health checks**: Monitoreo integrado de servicios

## Próximos Pasos

### ✅ Completado (Diciembre 2024)
- Stack VAVIR independiente con Auth Service
- Verificación municipal con códigos CEP
- API Gateway con seguridad y rate limiting
- Scripts de despliegue y backup automatizados

### 🔄 En Desarrollo
- Tests de resiliencia completos
- Integración con endpoints municipales reales
- Monitoreo avanzado con métricas Prometheus
- Configuración SSL para producción

### 📋 Roadmap
- Portales país integrados con VAVIR Gateway
- Dashboard de monitoreo en tiempo real
- Alertas automáticas por municipio
- Escalado horizontal de servicios críticos

## Licencia
Pendiente de definir.
