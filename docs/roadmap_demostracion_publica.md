# Roadmap Demostración Pública Inicial

Objetivo: Publicar una versión demostrativa que comunique la visión y permita explorar la estructura geográfica y potencial de expansión.

## Alcance Mínimo
- Landing page en `cocogum_central` explicando misión y dirección a portal Colombia.
- Portal Colombia: listado navegable País -> Región -> Departamento -> Municipio (datos reales cargados desde central).
- Muestra de imágenes optimizadas por municipio (si disponibles).
- Indicador de versión de catálogo geo y fecha de última actualización.
- Página narrativa: "Cómo funciona COCOGUM" (arquitectura y beneficios).

## Fases
1. Infra básica
   - docker-compose con central + postgres + redis + proxy.
   - App geo extraída a paquete reusable.
2. Catálogo geográfico
   - Carga completa municipios Colombia con mapping de regiones oficial.
   - Versionado (GeoDatasetVersion).
3. Portal Colombia
   - Proyecto separado (Django o static SPA) que consume API central.
   - Cache local de catálogos (TTL o snapshot JSON).
4. Imágenes Municipales
   - Reorganizar árbol media determinista.
   - Endpoint de imágenes y selección primaria/emblema.
5. Narrativa y Branding
   - Landing central + secciones (Visión, Estructura, Seguridad, Expansión Internacional).
   - Portal Colombia: sección "Participar" (placeholder registro futuro).
6. Publicación bilingüe (Iteración posterior)
   - i18n ES/PT en portal.

## Criterios de Éxito
- Tiempo de respuesta listado municipios < 500ms en cold start (tras primer cache).
- 0 duplicados de códigos DANE.
- Cambio de versión geo reconocido por portal en < 5 minutos.

## Riesgos
- Latencia inicial sin cache.
- Incompletitud mapping regiones retrasa narrativa.
- Sobrecarga en central si portal hace demasiadas llamadas (mitigar con agregado endpoint bulk).

## Métricas Post-Lanzamiento
- Nº visitas página narrativa.
- Nº llamadas API geo por tipo.
- Latencia media y p95.
