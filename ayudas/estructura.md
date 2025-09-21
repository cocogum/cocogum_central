# Estructura del Proyecto (Central)

Este repositorio contiene solo la aplicación central. Componentes geográficos (`cocogum_geo`) y contenido regional (`datos/regional_imagen`) fueron extraídos para portales específicos (ej. `portal_colombia`).

## Árbol lógico activo
```
central/            # settings, urls y wsgi activos
core/               # vistas internas (HomeView), modelos centrales futuros
api/                # endpoints REST centrales
adminsite/          # configuración y acciones del admin
ayudas/             # documentación interna
templates/          # plantillas (home.html, admin overrides)
packages/           # (vacío o con futuros paquetes reutilizables)
```

## Archivos deprecados
`settings.py` y `urls.py` en la raíz: mantienen comentario de DEPRECADO. Usar siempre `central/settings.py` y `central/urls.py`.

## Dependencias movidas
- `packages/cocogum_geo` (mover a repo portal_colombia)
- `datos/regional_imagen/` (mover a portal_colombia)

## Home
`core/views.py: HomeView` + `templates/home.html`. Se eliminó botón de versión geo.

## Comandos internos
`manage.py` añade `packages/` al sys.path para futuros paquetes reutilizables.

## Próximos pasos sugeridos
1. Añadir health check propio `/health` en `api/`.
2. Incorporar mecanismo de versionado backend en el contexto del home.
3. Publicar imagen Docker con etiqueta semántica y hash de commit.
