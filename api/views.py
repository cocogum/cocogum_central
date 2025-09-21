
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .auth import ServiceJWTAuthentication
from .models import BilleteraVavir
from .serializers import BilleteraVavirSerializer, ProfileSerializer, PasswordChangeSerializer
from django.conf import settings
from core.models import Participant, GovernanceRole
from core.audit import audit_log
from .serializers import ParticipantSerializer, GovernanceRoleSerializer
import os
import requests

class BilleteraDetailView(generics.RetrieveAPIView):
    queryset = BilleteraVavir.objects.all()
    serializer_class = BilleteraVavirSerializer
    lookup_field = 'usuario_id'

class ConsultarBilleteraVavir(APIView):
    """
    Consulta el saldo de Vavir de un usuario en el servicio Vavir.
    """
    def get(self, request, usuario_id):
        vavir_api_url = os.environ.get('VAVIR_API_URL', 'http://vavir:8000')
        url = f"{vavir_api_url}/billetera/usuario/{usuario_id}/"
        try:
            response = requests.get(url)
            if response.status_code == 200:
                return Response(response.json(), status=status.HTTP_200_OK)
            else:
                return Response({'error': 'No se encontró la billetera'}, status=response.status_code)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class SolicitarModificacionBilletera(APIView):
    """
    Solicita la modificación automática del saldo de Vavir en el servicio Vavir,
    solo si se cumplen las condiciones definidas (respaldo y aprobación).
    """
    def post(self, request):
        vavir_api_url = os.environ.get('VAVIR_API_URL', 'http://vavir:8000')
        data = request.data
        # Validaciones automáticas
        usuario_id = data.get('usuario_id')
        respaldo_objeto = data.get('respaldo_objeto')
        respaldo_contrato = data.get('respaldo_contrato')
        if not usuario_id:
            return Response({'error': 'usuario_id es obligatorio'}, status=status.HTTP_400_BAD_REQUEST)
        if not respaldo_objeto and not respaldo_contrato:
            return Response({'error': 'Debe existir respaldo de objeto físico o contrato'}, status=status.HTTP_400_BAD_REQUEST)
        # Solicitud a Vavir
        url = f"{vavir_api_url}/billetera/"
        try:
            response = requests.post(url, json=data)
            if response.status_code == 201:
                return Response(response.json(), status=status.HTTP_201_CREATED)
            else:
                return Response(response.json(), status=response.status_code)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class InternalParticipantCreateView(APIView):
    """Endpoint interno para creación de Participant desde microservicio registro.
    Requiere cabecera X-Internal-Auth con el token compartido.
    """
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        token = request.headers.get('X-Internal-Auth')
        expected = getattr(settings, 'INTERNAL_SHARED_TOKEN', None)
        if not expected or token != expected:
            return Response({'detail': 'Unauthorized'}, status=status.HTTP_401_UNAUTHORIZED)
        email = request.data.get('email')
        nombre = request.data.get('nombre')
        pais = request.data.get('pais')
        if not email:
            return Response({'detail': 'email requerido'}, status=status.HTTP_400_BAD_REQUEST)
        obj, created = Participant.objects.get_or_create(
            email=email,
            defaults={'nombre': nombre, 'pais': pais, 'role': Participant.Role.INVITADO}
        )
        # Si ya existía, actualizar datos básicos si vienen nuevos
        changed = False
        if not created:
            if nombre and obj.nombre != nombre:
                obj.nombre = nombre; changed = True
            if pais and obj.pais != pais:
                obj.pais = pais; changed = True
            if changed:
                obj.save(update_fields=['nombre', 'pais', 'actualizado_en'])
        # Auditoría explícita (actor desconocido: token interno) - se guarda como system si no hay user
        audit_log(actor=None, action='CREATE' if created else 'UPDATE', target_model='Participant', target_pk=obj.id,
                  metadata={'email': obj.email, 'created': created})
        return Response(ParticipantSerializer(obj).data)


class GovernanceRoleListCreateView(APIView):
    """Lista y crea roles de gobernanza. Requiere autenticación administrativa (token interno por ahora)."""
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        token = request.headers.get('X-Internal-Auth')
        expected = getattr(settings, 'INTERNAL_SHARED_TOKEN', None)
        if token != expected:
            return Response({'detail': 'Unauthorized'}, status=status.HTTP_401_UNAUTHORIZED)
        qs = GovernanceRole.objects.filter(activo=True).select_related('participant')
        serializer = GovernanceRoleSerializer(qs, many=True)
        return Response(serializer.data)

    def post(self, request):
        token = request.headers.get('X-Internal-Auth')
        expected = getattr(settings, 'INTERNAL_SHARED_TOKEN', None)
        if token != expected:
            return Response({'detail': 'Unauthorized'}, status=status.HTTP_401_UNAUTHORIZED)
        serializer = GovernanceRoleSerializer(data=request.data)
        if serializer.is_valid():
            instance = serializer.save()
            audit_log(actor=None, action='ROLE_ASSIGN', target_model='GovernanceRole', target_pk=instance.id,
                      metadata={'participant': instance.participant_id, 'rol': instance.rol, 'nivel': instance.nivel})
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class GovernanceRoleDeactivateView(APIView):
    """Desactiva (soft delete) un rol de gobernanza."""
    authentication_classes = []
    permission_classes = []

    def post(self, request, role_id):
        token = request.headers.get('X-Internal-Auth')
        expected = getattr(settings, 'INTERNAL_SHARED_TOKEN', None)
        if token != expected:
            return Response({'detail': 'Unauthorized'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            role = GovernanceRole.objects.get(id=role_id)
        except GovernanceRole.DoesNotExist:
            return Response({'detail': 'No encontrado'}, status=status.HTTP_404_NOT_FOUND)
        if not role.activo:
            return Response({'detail': 'Ya inactivo'}, status=status.HTTP_200_OK)
        role.activo = False
        role.save(update_fields=['activo', 'actualizado_en'])
        audit_log(actor=None, action='ROLE_DEACTIVATE', target_model='GovernanceRole', target_pk=role.id,
                  metadata={'participant': role.participant_id, 'rol': role.rol, 'nivel': role.nivel})
        return Response({'detail': 'Desactivado'})


class ProfileView(APIView):
    """Permite al usuario autenticado ver y actualizar su perfil (Participant asociado)."""
    def get(self, request):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            participant = request.user.participant
        except Participant.DoesNotExist:
            return Response({'detail': 'Participant no asociado'}, status=status.HTTP_404_NOT_FOUND)
        return Response(ProfileSerializer(participant).data)

    def patch(self, request):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            participant = request.user.participant
        except Participant.DoesNotExist:
            return Response({'detail': 'Participant no asociado'}, status=status.HTTP_404_NOT_FOUND)
        serializer = ProfileSerializer(participant, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            audit_log(actor=request.user, action='UPDATE', target_model='Participant', target_pk=participant.id,
                      metadata={'fields': list(serializer.validated_data.keys())})
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PasswordChangeView(APIView):
    """Cambia la contraseña del usuario autenticado."""
    def post(self, request):
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)
        serializer = PasswordChangeSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            audit_log(actor=request.user, action='OTHER', target_model='User', target_pk=request.user.id,
                      metadata={'event': 'password_change'})
            return Response({'detail': 'Contraseña actualizada'})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class InternalPingView(APIView):
    """Endpoint interno protegido por JWT para comprobación S2S.
    Enviar Authorization: Bearer <token> generado con create_service_jwt.
    """
    authentication_classes = [ServiceJWTAuthentication]
    permission_classes = []

    def get(self, request):
        claims = request.auth or {}
        return Response({
            'status': 'ok',
            'aud': claims.get('aud'),
            'iss': claims.get('iss'),
            'sub': claims.get('sub'),
            'exp': claims.get('exp'),
        })
