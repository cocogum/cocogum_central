# ADR 001: Separación de responsabilidades - COCOGUM Central vs Portales País

## Contexto
Necesitamos preparar un lanzamiento demostrativo. "cocogum_central" actuará como núcleo de confianza (autoridad emisora y certificadora). "portal_colombia" será la primera instancia de un portal país orientado a difusión, navegación geográfica y narrativa bilingüe (ES/PT en fase siguiente). Más adelante existirán otros portales (Brasil, Perú, etc.). El módulo geográfico desarrollado debe poder trasladarse sin fricción a los portales.

## Decisión
1. Mantener "cocogum_central" como autoridad de:
   - Identidades globales y emisión de COCOGUM ID.
   - Catálogos maestros (geografía, roles, estados).
   - Servicios de certificación (firmas/verificación de tokens para que portales confíen en datos).
2. Desacoplar la capa geográfica en una app reusable `cocogum_geo` (actualmente `geo`) que:
   - No dependa de otras apps de negocio.
   - Exponga modelos, serializers y viewsets neutrales.
   - Incluya comandos de carga (CSV/JSON) y versión de datasets.
3. Los portales país consumirán los catálogos vía API REST (GET read-only) con cache local (Redis o caché en memoria) y posibilidad de "snapshot" periódico.
4. El microservicio de registro (posterior) escribirá únicamente en central y notificará a portales mediante eventos (futuro: cola o webhook); la demo inicial puede usar un endpoint pull.
5. Infraestructura multi-sitio inicial: un reverse proxy (nginx/traefik) enruta:
   - `/` -> cocogum_central
   - `/portal/colombia` (o subdominio `colombia.` en fase posterior) -> portal_colombia

## Alternativas Consideradas
- Incluir todo en un solo monolito multi-tenant: más rápido pero reduce claridad de autoridad y dificulta spin-off de portales.
- Separar catálogos por país: duplicaría datos y perdería consistencia global.

## Consecuencias
Positivas:
- Reuso claro del módulo geográfico en cualquier portal.
- Evolución independiente de UI/experiencia de portales sin tocar la autoridad central.
- Facilitación de versión y auditoría de catálogos.
Negativas / Trade-offs:
- Requiere pipeline de publicación del paquete `cocogum_geo`.
- Latencia entre central y portales (mitigable con cache y snapshot local).

## Pasos Próximos
1. Refactor `geo` -> `cocogum_geo` (nombres de imports, AppConfig, paquete).
2. Añadir `pyproject.toml` mínimo para empaquetar.
3. Introducir modelo `GeoDatasetVersion` para controlar versiones de catálogos.
4. Añadir endpoint `/geo/version/` para que portales detecten cambios.
5. Crear esqueleto `portal_colombia` (proyecto Django ligero o static+fetch) que consuma `/api/geo/...`.

## Estado
Aprobado (implementación inmediata).
