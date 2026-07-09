from rest_framework import serializers

class VavirTransactionRequestSerializer(serializers.Serializer):
    """
    Valida los datos de entrada para una solicitud de transacción de Vavir.
    """
    user_id = serializers.CharField(max_length=255, required=True)
    amount = serializers.DecimalField(max_digits=19, decimal_places=4, required=True)
    # Puedes añadir otros campos necesarios para la transacción aquí
    # por ejemplo: 'description', 'target_user_id', etc.
    
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("El monto debe ser un valor positivo.")
        return value
