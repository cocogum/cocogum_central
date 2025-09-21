# ADR 0001: Separación Arquitectónica entre cocogum_central y Portales País

Fecha: 2025-09-20
Estado: Propuesto
Decisión Nº: 0001
Reemplaza a: -
Sustituido por: -

## Contexto
El sistema COCOGUM requiere distinguir entre:
- "cocogum_central": Autoridad de datos, certificación, identidad, versionado de catálogos y emisión de tokens/valores (Vavir).
- "Portales País": Interfases públicas y orientadas a exploración/consulta (ej. portal Colombia) con necesidades de lectura intensiva y menor criticidad transaccional.

Demandas clave:
1. Escalado independiente (central prioriza consistencia; portales priorizan latencia y cache).
2. Seguridad reforzada en central (superficie mínima de ataque).
3. Reusabilidad de paquetes (cocogum_geo como app reusable).
4. Evolución futura de microservicios (registro, certificación Vavir) sin romper el portal.
5. Soporte de múltiples portales simultáneos (países/regiones) reutilizando catálogos comunes.

## Decisión
Adoptar una separación lógica y de despliegue mediante:
- Contenedor dedicado para `cocogum_central` (APIs write + core read) detrás de Traefik.
- Uno o más contenedores para cada portal país (imagen base compartida modificando configuración de país / modo read-only).
- Paquetes reutilizables (`cocogum_geo`, futuros `cocogum_identity`, `cocogum_vavir`) instalados como dependencias en ambos.
- Interacción portal->central sólo vía APIs públicas autenticadas (sin acceso directo a DB interna).

## Alternativas Consideradas
1. Monolito único (central + portal en mismo proceso)
   - Pros: Simplicidad inicial, despliegue rápido
   - Contras: Mezcla dominios, dificulta escalado selectivo, aumenta superficie de riesgo.
2. Microservicios completos desde inicio (central, portal, registro, certificación separados)
   - Pros: Aislamiento, escalado granular
   - Contras: Complejidad prematura, sobrecarga operativa.
3. Multi-tenant único con subdominios dinámicos
   - Pros: Infra mínima, centralización absoluta
   - Contras: Dificulta tuning independiente y pruebas por portal.

## Justificación
La opción elegida balancea velocidad de implementación y preparación para evolución: aislamiento moderado (central vs portales) evitando una explosión temprana de servicios. Permite introducir posteriormente microservicios (registro, certificación) sin refactor crítico del portal.

## Implicaciones
- Técnicas: Necesidad de definir contrato de APIs claras y versionadas. Uso de caching agresivo en portales sin afectar consistencia central.
- Seguridad: Se puede aplicar hardening específico a central (rate limiting estricto, scopes mínimos) diferente al portal.
- Infra: Traefik gestionará routers distintos (e.g. host/path) para separar tráfico.
- Operativa: Pipelines CI/CD separados por imagen.
- Deuda: No se separan aún firmas y certificación en un servicio dedicado (aceptado temporalmente).

## Métricas de Validación
- p95 latencia portal <= 250ms en lecturas catálogos.
- Error rate < 0.5% en portal derivado de fallos central.
- Capacidad de desplegar portal sin reiniciar central (>= 95% de despliegues).

## Acciones Inmediatas
1. Añadir carpeta `docs/` y plantilla ADR (hecho con este documento).
2. Configurar en `docker-compose.yml` un futuro servicio `portal_colombia` (placeholder sin build aún).
3. Definir en `conf/urls.py` separación clara de namespaces.
4. Generar ADR complementario para certificación Vavir (próximo: 0002).

## Notas
El portal inicialmente podría reutilizar la misma base de código Django con settings de solo lectura antes de evolucionar a frontend desacoplado.
