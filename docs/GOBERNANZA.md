# Gobernanza COCOGUM (MVP)

Este documento describe el primer modelo de gobernanza técnica para COCOGUM Central.

## Objetivos
- Asignar responsabilidades jerárquicas (global, regional, departamental, municipal).
- Permitir múltiples roles administrativos sobre un mismo ámbito.
- Habilitar desactivación (soft delete) sin pérdida histórica.

## Modelo de Datos
### Participant (extensiones nuevas)
Campos añadidos:
- email (único opcional, para integración registro)
- nombre
- pais (ISO-3166 ALPHA-2/3)
- autogeneración de `codigo_global` si está vacío usando secuencia `GLOBAL` => formato `CG-00000001`.

### GovernanceRole
| Campo | Tipo | Descripción |
|-------|------|------------|
| participant | FK Participant | Usuario sujeto al rol |
| nivel | GLOBAL/REGION/DEPARTAMENTO/MUNICIPIO | Ámbito jerárquico |
| rol | ADMIN/MOD/REV/OP | Tipo de rol operativo |
| codigo_ambito | Char(50) nullable | Código geo (dep/mun/reg) según catálogos (vacío si GLOBAL) |
| activo | bool | Soft delete |
| creado_en / actualizado_en | timestamps | Auditoría |

Constraint única: (participant, nivel, codigo_ambito, rol) evita duplicados exactos.

## API Interna (Token compartido)
Cabecera: `X-Internal-Auth: <INTERNAL_SHARED_TOKEN>`

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| POST | /api/internal/participants/ | Crea/actualiza participante idempotente |
| GET  | /api/internal/governance/roles/ | Lista roles activos |
| POST | /api/internal/governance/roles/ | Crea rol (JSON) |
| POST | /api/internal/governance/roles/{id}/deactivate/ | Desactiva rol |

### Crear rol ejemplo
```json
{
  "participant": 5,
  "rol": "ADMIN",
  "nivel": "REGION",
  "codigo_ambito": "REG-CENTRO"
}
```

## Escenarios de Uso
1. Aprobación de registro: asignar rol OPERADOR municipal.
2. Elevación a moderador regional: agregar nuevo GovernanceRole (no reemplaza anterior; ambos conviven).
3. Revocación temporal: desactivar rol => histórico consultable si se implementa endpoint futuro de roles inactivos.

## Próximos Pasos (Futuros)
- Endpoints públicos de lectura de gobernanza agregada.
- Auditoría detallada (usuario que asigna). Añadir `asignado_por`.
- Versionado y historial: tabla de logs o uso de Django Simple History.
- Políticas: Enforcer centralizado (decorador permission) transformando roles en permisos concretos.
- Cache de roles (Redis) con invalidación al crear/desactivar.

## Consideraciones Seguridad
- Token interno debe rotarse (cron + variable env).
- Limitar IP origen de endpoints internos (Traefik middlewares) en producción.
- Añadir rate limit (Traefik / Django Rest Throttling) para evitar abuso interno.

## Checklist Hardening (Siguiente iteración)
- [ ] Implementar decorador de permiso que traduzca GovernanceRole a permisos de acción (e.g. puede_aprobar_registro, puede_asignar_rol).
- [ ] Endpoint para listar roles inactivos (auditoría).
- [ ] Campo `asignado_por` y `revocado_por` en GovernanceRole (nuevos FK al User).
- [ ] Métricas Prometheus (conteo roles por nivel) y dashboard inicial.
- [ ] Cache de roles en Redis con invalidación; TTL adaptable.
- [ ] Rotación automatizada de INTERNAL_SHARED_TOKEN (script + doble aceptación).
- [ ] Reemplazar token estático por JWT firmado con clave interna.

## Cuentas Especiales y Grupos (MVP Actual)

Usuarios creados por `python manage.py init_governance`:

| Usuario | Tipo | Descripción | Superuser | Visible en admin | Grupos |
|---------|------|-------------|-----------|------------------|--------|
| cocogum0000 | SU oculto | Respaldo de emergencia, uso excepcional | Sí | No (list) | n/a |
| admin0000 | SU visible | Superusuario operativo principal | Sí | Sí | n/a |
| admin000 | Admin pleno | Todos los privilegios excepto eliminar usuario (delete_user) | No | Sí | FULL_ADMIN |
| admin00 | Editor | Add/Change en modelos negocio, sin delete ni user mgmt | No | Sí | EDIT_ADMIN |
| admin0 | Operador | Sólo creación (add) datos clave (producto, contrato, billetera) | No | Sí | OPERATOR |

Grupos y permisos asignados:

- FULL_ADMIN: todos los permisos menos `auth.delete_user`.
- EDIT_ADMIN: `add_` y `change_` sobre modelos de negocio (Participants, EmpresaBase, Producto, ContratoServicio, BilleteraVavir, Profesion, Red).
- OPERATOR: sólo `add_` en Producto, ContratoServicio y BilleteraVavir.

Re-ejecución del comando es idempotente: no sobreescribe contraseñas de usuarios que ya iniciaron sesión.

Comando:
```
python manage.py init_governance --password "NuevaClaveSegura123!"
```

Sugerencia: cambiar contraseña inicial de cada cuenta tras el primer login y almacenar en gestor seguro.

## Limitaciones MVP
- Sin validación cruzada del `codigo_ambito` todavía: confiar en upstream (catálogo geo).
- Sin jerarquía implícita (ej: ADMIN GLOBAL no autoriza automáticamente escritura regional en API) — se definirá en capa de permisos.
