# Roadmap Demostración Pública

Objetivo: Alcanzar una versión funcional visible que demuestre catálogo geográfico, identidad básica y narrativa del proyecto sin exponer todavía certificación avanzada.

## Hitos

### Hito 1: Base Documental (Fase 0)
- ADR 0001 (arquitectura central vs portales) ✅
- Documento arquitectura inicial ✅
- Roadmap público (este documento) ✅

### Hito 2: Core de Identidad (Fase 1)
- App core con Participant y Empresa (stub)
- Generación de COCOGUM ID temporal
- Ciclo de roles enumerado

### Hito 3: Catálogo Geográfico Operativo (Fase 2)
- Ingesta real CSV
- Normalizaciones pendientes (departamentos, regionales)
- Árbol media final reorganizado
- Endpoint bulk export (si se requiere para portal)

### Hito 4: Registro Distribuido (Fase 3)
- Diseño boundaries microservicio registro
- API de registro básica (crear solicitud)
- Proceso aprobación -> creación en central
- Notificaciones email (console backend)

### Hito 5: Portal País Inicial
- Servicio portal_colombia (read-only)
- Consumo API /geo/* y listado entidades
- Página narrativa + i18n ES/PT estructura base

### Hito 6: Certificación Vavir MVP (Posterior a demo pública si se requiere mostrar potencial)
- ADR certificación
- Esquema certificación y emisión síncrona
- Firma tokens + verificación

## Criterios de Salida Demo Pública
- Homepage central activa
- /geo/version funcional con dataset cargado
- Registro de participante funciona (flujo manual) o stub visible
- Portal país navegable con datos geográficos reales
- Documentación: arquitectura + ADR + roadmap accesibles

## Riesgos y Mitigación
- Retraso en normalización geo: priorizar ingesta temprana -> tests integridad.
- Complejidad certificación anticipada: posponer a post-demo.
- Sobre-carga de microservicios: mantener monolito central + portal separado hasta validar tracción.

## Métricas Iniciales
- Tiempo de ingesta dataset geo < 5 min
- Latencia p95 /geo/municipalities < 300ms
- Errores 5xx < 1% durante navegación portal demo

## Próximos Pasos
1. Implementar modelos core.
2. Ingesta real dataset geo.
3. Diseño microservicio registro.
