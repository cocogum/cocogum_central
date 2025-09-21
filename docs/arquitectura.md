# Arquitectura Inicial COCOGUM

## Visión General
COCOGUM se estructura en un núcleo de autoridad (cocogum_central) y superficies de exposición pública (Portales País). El núcleo garantiza integridad, certificación y versionado; los portales optimizan la distribución y experiencia de consulta.

## Capas Principales
1. Identidad y Participación (futuro `cocogum_identity`)
2. Catálogos Geográficos (`cocogum_geo`)
3. Registro y Onboarding (microservicio futuro)
4. Certificación y Tokens de Valor (Vavir)
5. Portales País (lectura + caching)
6. Observabilidad y Auditoría

## Flujos Clave (MVP)
- Registro de participante: portal / registro -> microservicio -> aprobación manual -> creación en central.
- Consulta geográfica: portal -> API central /geo/* -> cache.
- Emisión Vavir (posterior): empresa + contrato + evidencia -> certificación -> token firmado -> transacción condicionada.

## Componentes
- Django (central): API REST, administración, firma (fase inicial).
- Traefik: reverse proxy y routers.
- Postgres: persistencia relacional.
- Redis: cache + colas (futuro pipeline certificación).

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

## Próximos Pasos Inmediatos
1. Crear ADR certificación Vavir.
2. Añadir modelos core (app `core`).
3. Ejecutar ingesta real del dataset geo.
