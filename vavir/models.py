from django.db import models
import uuid

# Por ahora, podemos mantener este archivo simple.
# En el futuro, podrías usarlo para guardar un registro o log de las transacciones
# que se certifican aquí antes de enviarlas al microservicio de Vavir.

class VavirCertificationLog(models.Model):
    """
    Un registro de auditoría para cada solicitud de transacción que
    cocogum_central certifica.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id_solicitante = models.CharField(max_length=255, db_index=True)
    monto_solicitado = models.DecimalField(max_digits=19, decimal_places=4)
    es_certificado = models.BooleanField(default=False)
    respuesta_servicio_vavir = models.JSONField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        status = "CERTIFICADO" if self.es_certificado else "RECHAZADO"
        return f"{self.timestamp.isoformat()} - {self.user_id_solicitante} - {self.monto_solicitado} - {status}"
