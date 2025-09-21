# Servicio de Registro (FastAPI)

Flujo mínimo:
1. POST /registrations/ (token X-Registro-Token) crea registro en estado DRAFT.
2. POST /registrations/{id}/submit lo marca SUBMITTED.
3. POST /registrations/{id}/review (X-Internal-Auth) approve=true llama a Central para crear Participant.

Seguridad inicial: tokens compartidos vía cabeceras.

Variables relevantes:
- REGISTRO_SHARED_TOKEN
- INTERNAL_SHARED_TOKEN
- CENTRAL_INTERNAL_ENDPOINT (URL al endpoint interno en central)

Base de datos local: SQLite en data/registro.db por defecto; configurable con REGISTRO_DB_URL.
