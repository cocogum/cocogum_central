# Ayudas / Documentación Interna

Repositorio de notas operativas y de desarrollo para **COCOGUM Central**.

## Índice
- [Home / Landing](home.md)
- [Personalización Admin Django](admin.md)
- (Próximamente) Gobernanza y auditoría
- (Próximamente) Comandos de gestión
- (Próximamente) Endpoints internos

## Convenciones
- Archivos en español, concisos y accionables.
- Cada documento debe indicar propósito y pasos de extensión.
- Mantener ejemplos cortos (preferir referencia a código existente).

## Nota sobre entorno
Ejecutar siempre comandos de mantenimiento dentro del contenedor para garantizar dependencias correctas:
```
docker compose -f docker-compose.local.yml exec app python manage.py check
```
Evitar usar el Python del host a menos que exista un virtualenv replicando `requirements.txt`.

## Archivos deprecados
`settings.py` y `urls.py` en la raíz: NO usar. Configuración activa en `central/`.

## Cómo extender
Si agregas un nuevo módulo o microservicio, crea un archivo `*.md` explicando:
1. Objetivo.
2. Estructura de archivos clave.
3. Flujo principal (diagramas opcionales en texto ASCII).
4. Pasos de despliegue / pruebas rápidas.

## Actualización
Revisar estos documentos antes de cada release para asegurar que no haya información obsoleta.
