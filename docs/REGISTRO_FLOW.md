# Flujo Microservicio Registro -> Central

## Estados
- DRAFT: Registro creado, editable.
- SUBMITTED: Enviado para revisión.
- APPROVED: Aprobado y Participant creado en Central.
- REJECTED: Rechazado con motivo.

## Endpoints Registro (FastAPI)
| Método | Ruta | Descripción | Headers |
|--------|------|-------------|---------|
| POST | /registrations/ | Crea registro (DRAFT) | X-Registro-Token |
| GET | /registrations/{id} | Consulta registro | X-Registro-Token |
| POST | /registrations/{id}/submit | Pasa a SUBMITTED | X-Registro-Token |
| POST | /registrations/{id}/review | Aprueba/Rechaza | X-Internal-Auth |

## Endpoint Central
| Método | Ruta | Descripción | Headers |
|--------|------|-------------|---------|
| POST | /api/internal/participants/ | Crea Participant idempotente | X-Internal-Auth |

## Secuencia Aprobación
1. Cliente -> Registro: POST /registrations/ (token) => id (DRAFT)
2. Cliente -> Registro: POST /registrations/{id}/submit (token) => SUBMITTED
3. Operador interno -> Registro: POST /registrations/{id}/review {approve:true} (internal token)
4. Registro -> Central: POST /api/internal/participants/ (internal token)
5. Central responde 200/201; Registro marca APPROVED.

## Seguridad Inicial
Tokens compartidos vía cabeceras:
- X-Registro-Token: para crear y someter registros.
- X-Internal-Auth: para revisión y llamada a Central.

Se migrará a autenticación con firma/rotación y auditoría futura (ADR pendiente).

## Errores Comunes
| Código | Causa |
|--------|-------|
| 400 | Email duplicado / estado inválido |
| 401 | Token inválido |
| 404 | ID inexistente |
| 502 | Falla comunicación con Central |

## Próximas Mejoras
- Rate limiting y throttling.
- Webhooks de eventos (APPROVED/REJECTED).
- Enriquecimiento geográfico/validaciones país.
- Auditoría append-only de decisiones.
