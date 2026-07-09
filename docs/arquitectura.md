# Arquitectura COCOGUM Central + VAVIR Independiente

## Visión General
COCOGUM implementa una arquitectura híbrida con un núcleo central de autoridad (cocogum_central) y un sistema independiente de valores virtuales (VAVIR) que puede funcionar autónomamente para garantizar resiliencia ante ataques.

⚠️ **IMPORTANTE**: A partir de 2024, VAVIR opera como **stack completamente independiente** con su propio Auth Service y verificación municipal para garantizar continuidad operativa incluso si COCOGUM Central falla.

## Arquitecturas Paralelas

### 🏛️ **COCOGUM Central** (Núcleo de Autoridad)
- **Propósito**: Certificación, administración, portales país
- **Componentes**: Django + DRF, PostgreSQL, Traefik
- **Responsabilidades**: Registro empresas, gestión geográfica, auditoría
- **Alta disponibilidad**: Importante pero no crítica para VAVIR

### 🛡️ **Stack VAVIR Independiente** (Sistema Crítico)
- **Propósito**: Procesamiento de valores virtuales resiliente
- **Componentes**: Auth Service + VAVIR Service + API Gateway
- **Responsabilidades**: Transacciones, verificación municipal, continuidad
- **Alta disponibilidad**: **CRÍTICA** - debe funcionar 24/7 independientemente

📖 **Ver documentación completa**: `ARQUITECTURA_VAVIR_INDEPENDIENTE.md`

## Capas Principales (Arquitectura Integrada)
1. **Identidad y Participación** (cocogum_central)
2. **Catálogos Geográficos** (cocogum_central) 
3. **Registro y Onboarding** (microservicio + cocogum_central)
4. **🆕 Auth Service Independiente** (verificación municipal CEP)
5. **🆕 VAVIR Service Independiente** (transacciones resilientes)
6. **🆕 API Gateway VAVIR** (exposición controlada países)
7. **Portales País** (lectura + caching)
8. **Observabilidad y Auditoría** (ambos stacks)

## Flujos Clave

### 🏛️ **Flujos COCOGUM Central**
- **Registro de participante**: portal → microservicio registro → aprobación manual → creación en central
- **Consulta geográfica**: portal → API central /geo/* → cache
- **Certificación empresas**: EFAM/EMIL/EMPRODEM → verificación → registro en BD Central

### 🛡️ **Flujos VAVIR Independiente** (CRÍTICO)
1. **Autenticación empresa**: 
   - Empresa → Auth Service → verificación en BD Central → JWT token
2. **Autorización transacción**:
   - Token empresa → Auth Service → extracción código CEP → verificación municipal M2M → token transacción
3. **Procesamiento VAVIR**:
   - Token transacción → VAVIR Service → validación obligatoria Auth Service → transacción → notificación municipal

### 🔄 **Flujo de Verificación Municipal (M2M)**
```
VAVIR Transaction Request
    ↓
Auth Service extrae CEP del número afiliado (ej: 12345-67890-123 → CEP: 12345)
    ↓
Auth Service contacta: https://api.municipio.12345.cocogum.org/verify-affiliate/12345-67890-123
    ↓ 
Municipio verifica autoridad del afiliado y límites
    ↓
Si válido: genera token transacción temporal (5min)
    ↓
VAVIR procesa solo con token válido + notifica completación
```

## Componentes Técnicos

### 🏛️ **Stack COCOGUM Central**
- **Django + DRF**: API REST, administración, certificación empresas
- **Traefik**: reverse proxy y routers  
- **PostgreSQL**: persistencia relacional (compartida con Auth Service)
- **Redis**: cache + colas
- **Nginx**: servicio de estáticos

### 🛡️ **Stack VAVIR Independiente** 
- **Auth Service (FastAPI)**: autenticación empresas + verificación municipal CEP
- **VAVIR Service (FastAPI)**: procesamiento transacciones con verificación obligatoria
- **API Gateway (Nginx)**: exposición controlada con rate limiting y SSL
- **PostgreSQL VAVIR**: base de datos independiente para transacciones
- **Redis VAVIR**: cache de verificaciones municipales y tokens
- **Monitoring**: health checks independientes

### 🔗 **Integraciones**
- **Auth Service ↔ COCOGUM Central DB**: acceso solo lectura para certificación empresas
- **Auth Service ↔ Municipios**: verificación M2M usando códigos CEP
- **VAVIR ↔ Auth Service**: verificación obligatoria de cada transacción
- **API Gateway ↔ Países**: exposición controlada por geolocalización

## Separación de Dominios
- Central: write + authoritative read.
- Portal: read-only, sin credenciales de escritura.
- Servicios futuros: registro, certificación, firma tokens podrán separarse cuando la carga o riesgo lo justifique.

## Datos Geográficos
Jerarquía: Country -> Region -> Department -> Municipality -> MunicipalityImage.
Versionado: Modelo `GeoDatasetVersion` con checksum determinístico y endpoint /geo/version/.

## Identidad (Planeado)
COCOGUM ID: identificador estable global, convertible de temporal a definitivo tras validaciones (estructura a definir en ADR futuro).

## Certificación (Planeado)
Tokens Vavir emitidos solo tras verificación documental y contractual; payload firmado Ed25519 y endpoint de verificación pública.

## Seguridad Inicial
- Segmentación de servicios vía redes internas docker.
- SECRET_KEY y claves de firma via entorno.
- Rate limiting se planifica en Traefik (fase posterior).

## Observabilidad (Plan)
- Logging estructurado JSON.
- Métricas (Prometheus) para emisiones, latencia verificación, errores.
- Auditoría append-only para certificación.

## Roadmap Resumido
Fase 0: ADRs y documentación base.
Fase 1: Modelos core (Participant, Empresa básica, roles).
Fase 2: Ingesta geo real y normalizaciones finales.
Fase 3: Registro distribuido.
Fase 4: Jerarquía empresas + proyectos.
Fase 5: Certificación Vavir MVP.
Fase 6: Certificación avanzada (revocación, auditoría, métricas).
Fase 7: Portales país productivos + i18n.

## Decisiones Clave (ADRs)
- 0001 Separación central vs portales.
- 0002 (pendiente) Certificación Vavir.
- 0003 (pendiente) COCOGUM ID.

## Estado Actual y Próximos Pasos

### ✅ **Completado (Diciembre 2024)**
1. **Stack VAVIR Independiente**: Arquitectura completa implementada
2. **Auth Service**: Verificación municipal CEP + autenticación empresas
3. **VAVIR Service**: Transacciones con verificación obligatoria
4. **Docker Compose**: Configuración independiente (`docker-compose.vavir.yml`)
5. **API Gateway**: Nginx con SSL, rate limiting y seguridad
6. **Documentación**: Manuales completos de arquitectura y despliegue

### 🔄 **En Curso**
1. **Testing**: Despliegue y pruebas del stack VAVIR independiente
2. **Certificados SSL**: Configuración para producción
3. **Monitoreo**: Implementación de métricas y alertas

### 📋 **Próximos Pasos**
1. **Despliegue VAVIR**: `docker-compose -f docker-compose.vavir.yml up -d`
2. **Pruebas de resiliencia**: Verificar funcionamiento con COCOGUM Central caído
3. **Integración municipal**: Configurar endpoints municipales para verificación CEP
4. **Portales país**: Actualizar para usar API Gateway VAVIR
5. **Monitoreo avanzado**: Métricas de transacciones y verficaciones municipales

### 📚 **Documentación Disponible**
- `ARQUITECTURA_VAVIR_INDEPENDIENTE.md`: Arquitectura completa del stack independiente
- `MANUAL_DESPLIEGUE_VAVIR.md`: Guía paso a paso de despliegue y troubleshooting
- `docker-compose.vavir.yml`: Configuración de servicios independientes
- `.env.vavir`: Variables de entorno para stack VAVIR
