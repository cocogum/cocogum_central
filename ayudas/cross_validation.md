# Sistema de Validación Cruzada COCOGUM

## Descripción General

El **Sistema de Validación Cruzada** es el mecanismo de seguridad que garantiza la coherencia y previene fraudes en las transacciones VAVIR mediante la validación simultánea desde dos canales independientes:

1. **Canal EMPRODEM**: Datos desde el sistema municipal
2. **Canal Red**: Validación desde la Red Comercial/Técnica/Comunal correspondiente

## Principio de Funcionamiento

> **"Si existe un dato de parte de la EMPRODEM pero si no ha sido validado por la Red, viene la pregunta obligatoria: ¿Qué pasó? Y hasta que no se resuelva, no se acepta la transacción."**

### Flujo de Validación

```mermaid
graph TD
    A[Transacción VAVIR Iniciada] --> B{¿Datos EMPRODEM?}
    B -->|Sí| C[Registro Canal EMPRODEM]
    B -->|No| D[Esperar EMPRODEM]
    
    C --> E{¿Validación Red?}
    E -->|Sí| F[Verificar Consistencia]
    E -->|No| G[BLOQUEO: Pendiente Red]
    
    F --> H{¿Datos Consistentes?}
    H -->|Sí| I[✅ TRANSACCIÓN APROBADA]
    H -->|No| J[🚨 DISCREPANCIA DETECTADA]
    
    J --> K[BLOQUEO AUTOMÁTICO]
    K --> L[Alerta Administradores]
    L --> M[Resolución Manual]
    M --> N[Transacción Liberada]
    
    G --> O[Monitoreo Pendientes]
    O --> P[Alerta Tiempo Límite]
```

## Estados de Validación

| Estado | Descripción | Acción |
|--------|-------------|---------|
| `PENDING_EMPRODEM` | Esperando validación municipal | Monitorear |
| `PENDING_RED` | Esperando validación Red | **BLOQUEO** |
| `VALIDATED_BOTH` | Ambos canales validados | ✅ Procesar |
| `DISCREPANCY_DETECTED` | Inconsistencia detectada | 🚨 **BLOQUEO** |
| `BLOCKED` | Transacción bloqueada | ❌ No procesar |
| `RESOLVED` | Discrepancia resuelta | ✅ Procesar |

## Casos de Uso

### Caso 1: Validación Normal (Exitosa)

```json
{
  "scenario": "Validación completa",
  "steps": [
    {
      "step": 1,
      "channel": "EMPRODEM",
      "data": {
        "transaction_id": "TXN-ABC123",
        "cep_code": "12345",
        "amount": 100.00,
        "timestamp": "2024-10-30T10:00:00Z"
      }
    },
    {
      "step": 2,
      "channel": "RED_COMERCIAL",
      "data": {
        "transaction_id": "TXN-ABC123",
        "numero_afiliado": "12345-67890-123",
        "amount": 100.00,
        "timestamp": "2024-10-30T10:00:30Z"
      }
    }
  ],
  "result": "VALIDATED_BOTH - Transacción aprobada"
}
```

### Caso 2: Validación Incompleta (Bloqueo)

```json
{
  "scenario": "Solo EMPRODEM, sin Red",
  "problem": "Dato de EMPRODEM sin validación Red",
  "question": "¿Qué pasó con la validación Red?",
  "action": "BLOQUEO automático hasta resolver",
  "alert_level": "HIGH"
}
```

### Caso 3: Discrepancia Detectada

```json
{
  "scenario": "Montos inconsistentes",
  "emprodem_amount": 100.00,
  "red_amount": 150.00,
  "discrepancy": "Diferencia de 50.00",
  "action": "BLOQUEO + Alerta administradores",
  "requires_manual_resolution": true
}
```

## API Endpoints

### 1. Validación EMPRODEM (Sistema Municipal)

```http
POST /api/internal/validation/emprodem/
X-Internal-Auth: <INTERNAL_SHARED_TOKEN>
Content-Type: application/json

{
  "transaction_id": "TXN-ABC123",
  "cep_code": "12345",
  "amount": 100.00,
  "timestamp": "2024-10-30T10:00:00Z",
  "emprodem_id": "EMPRODEM_001"
}
```

### 2. Validación Red (Red Comercial/Técnica/Comunal)

```http
POST /api/internal/validation/red/
Authorization: Bearer <SERVICE_JWT>
Content-Type: application/json

{
  "transaction_id": "TXN-ABC123",
  "numero_afiliado": "12345-67890-123",
  "amount": 100.00,
  "red_type": "red_comercial",
  "timestamp": "2024-10-30T10:00:30Z"
}
```

### 3. Consultar Estado de Transacción

```http
GET /api/internal/validation/status/TXN-ABC123/
Authorization: Bearer <SERVICE_JWT>
```

### 4. Transacciones Pendientes

```http
GET /api/internal/validation/pending/?hours_old=1
Authorization: Bearer <SERVICE_JWT>
```

### 5. Transacciones Bloqueadas

```http
GET /api/internal/validation/blocked/
Authorization: Bearer <SERVICE_JWT>
```

### 6. Resolver Discrepancia

```http
POST /api/internal/validation/resolve/TXN-ABC123/
Authorization: Bearer <SERVICE_JWT>
Content-Type: application/json

{
  "resolution_notes": "Monto corregido tras verificación manual"
}
```

## Verificaciones de Consistencia

### 1. Validación de Montos
- Los montos de EMPRODEM y Red deben coincidir exactamente
- Diferencias → Discrepancia automática

### 2. Validación Temporal
- Tolerancia máxima: 5 minutos entre validaciones
- Diferencias mayores → Discrepancia temporal

### 3. Validación de Participante
- CEP del EMPRODEM debe corresponder al participante
- Número de afiliado debe existir y estar activo

## Alertas y Monitoreo

### Alertas Automáticas

1. **Validación Pendiente > 1 hora**
   - Nivel: WARNING
   - Acción: Notificar administradores

2. **Discrepancia Detectada**
   - Nivel: CRITICAL  
   - Acción: Bloqueo + Notificación inmediata

3. **Transacciones Bloqueadas > 24 horas**
   - Nivel: HIGH
   - Acción: Escalamiento a supervisores

### Panel de Control

El sistema incluye un panel de control para administradores que muestra:

- Transacciones en tiempo real
- Estado de validaciones pendientes
- Discrepancias detectadas
- Métricas de rendimiento
- Logs de auditoría

## Configuración

### Variables de Entorno

```bash
# Token compartido para autenticación EMPRODEM
INTERNAL_SHARED_TOKEN=<hex_64_chars>

# Configuración JWT para servicios
SERVICE_JWT_SECRET=<jwt_secret>
SERVICE_JWT_ALGORITHM=HS256
SERVICE_JWT_EXPIRATION_HOURS=1

# Configuración de alertas
VALIDATION_TIMEOUT_HOURS=1
DISCREPANCY_ALERT_EMAIL=admin@cocogum.org
```

### Base de Datos

El sistema utiliza el modelo `TransactionValidation` para almacenar:

- Estado de cada validación
- Datos de ambos canales
- Timestamps de validación
- Información de discrepancias
- Resoluciones manuales

## Casos de Prueba

### Script de Prueba Automatizado

```bash
cd /home/cocogum_central/cocogum_central
python3 scripts/test_cross_validation.py
```

### Escenarios Incluidos

1. **Validación Completa**: Ambos canales → Éxito
2. **Validación Incompleta**: Solo EMPRODEM → Bloqueo  
3. **Discrepancia de Montos**: Datos inconsistentes → Bloqueo
4. **Consulta Pendientes**: Listado de validaciones pendientes
5. **Consulta Bloqueadas**: Listado de transacciones bloqueadas

## Troubleshooting

### Problema: Transacción Bloqueada

**Síntoma**: Estado `PENDING_RED` por más de 1 hora

**Posibles Causas**:
- Red no está enviando validaciones
- Problema de conectividad Red → COCOGUM Central
- Error en identificación de participante

**Solución**:
1. Verificar logs de la Red correspondiente
2. Validar conectividad de servicios
3. Confirmar datos del participante

### Problema: Discrepancia Detectada

**Síntoma**: Estado `DISCREPANCY_DETECTED`

**Posibles Causas**:
- Errores de captura en EMPRODEM o Red
- Modificación de transacción en tránsito
- Problemas de sincronización temporal

**Solución**:
1. Revisar logs de ambos canales
2. Verificar datos originales
3. Resolución manual con justificación

## Logs de Auditoría

Todas las operaciones del sistema quedan registradas:

```json
{
  "timestamp": "2024-10-30T10:00:00Z",
  "event": "VALIDATION_REGISTERED",
  "channel": "EMPRODEM",
  "transaction_id": "TXN-ABC123",
  "participant": "12345-67890-123",
  "data": { "amount": 100.00 }
}
```

## Integración con VAVIR

El sistema de validación cruzada se integra directamente con VAVIR:

1. **Antes del procesamiento**: Verificación obligatoria
2. **Durante el procesamiento**: Monitoreo continuo  
3. **Después del procesamiento**: Logging de auditoría

Esta integración garantiza que **ninguna transacción VAVIR se procese sin validación cruzada completa**.

---

## Próximos Pasos

1. **Implementar alertas por email/SMS**
2. **Crear dashboard web en tiempo real**
3. **Agregar métricas avanzadas de rendimiento**
4. **Implementar ML para detección de patrones anómalos**