from rest_framework import serializers
from .models import BilleteraVavir
from core.models import Participant, GovernanceRole

class BilleteraVavirSerializer(serializers.ModelSerializer):
    class Meta:
        model = BilleteraVavir
        fields = ['usuario_id', 'saldo', 'moneda', 'actualizada_en']


class ParticipantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Participant
        fields = [
            'id', 'codigo_global', 'email', 'nombre', 'pais', 'role', 'estado_activo', 'creado_en', 'actualizado_en'
        ]


class GovernanceRoleSerializer(serializers.ModelSerializer):
    participant_codigo = serializers.CharField(source='participant.codigo_global', read_only=True)

    class Meta:
        model = GovernanceRole
        fields = [
            'id', 'participant', 'participant_codigo', 'rol', 'nivel', 'codigo_ambito', 'activo', 'creado_en', 'actualizado_en'
        ]


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Participant
        fields = ['id', 'codigo_global', 'email', 'nombre', 'pais', 'role']
        read_only_fields = ['id', 'codigo_global', 'role', 'email']


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, required=True)
    new_password = serializers.CharField(write_only=True, required=True, min_length=8)

    def validate(self, data):
        user = self.context['request'].user
        if not user.check_password(data['current_password']):
            raise serializers.ValidationError({'current_password': 'Incorrecta'})
        # Puedes añadir validaciones de fortaleza aquí (longitud, números, etc.)
        return data

    def save(self, **kwargs):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save(update_fields=['password'])
        return user
