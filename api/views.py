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


# ===============================
# INTEGRACIÓN VAVIR
# ===============================

class VavirAccountCreateView(APIView):
    """Crear cuenta VAVIR para participante (solo interno)"""
    authentication_classes = [ServiceJWTAuthentication]
    
    def post(self, request):
        try:
            from core.vavir_client import create_vavir_account
            import asyncio
            
            data = request.data
            holder_id = data.get('holder_id')
            holder_name = data.get('holder_name')
            account_type = data.get('account_type', 'personal')
            
            if not holder_id or not holder_name:
                return Response({'error': 'holder_id y holder_name son requeridos'}, 
                              status=status.HTTP_400_BAD_REQUEST)
            
            # Ejecutar la operación asíncrona
            result = asyncio.run(create_vavir_account(
                holder_id=holder_id,
                holder_name=holder_name,
                account_type=account_type,
                holder_email=data.get('holder_email'),
                initial_balance=data.get('initial_balance', '0.00'),
                metadata_info=data.get('metadata_info', {})
            ))
            
            audit_log(
                actor=None,
                action='CREATE',
                target_model='VavirAccount',
                target_pk=result.get('id'),
                metadata={'holder_id': holder_id, 'account_type': account_type}
            )
            
            return Response(result, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VavirCreditView(APIView):
    """Acreditar VAVIR a cuenta (solo interno)"""
    authentication_classes = [ServiceJWTAuthentication]
    
    def post(self, request):
        try:
            from core.vavir_client import credit_vavir
            import asyncio
            import uuid
            from decimal import Decimal
            
            data = request.data
            account_id = data.get('account_id')
            amount = data.get('amount')
            description = data.get('description')
            
            if not account_id or not amount or not description:
                return Response({'error': 'account_id, amount y description son requeridos'}, 
                              status=status.HTTP_400_BAD_REQUEST)
            
            # Ejecutar la operación asíncrona
            result = asyncio.run(credit_vavir(
                account_id=uuid.UUID(account_id),
                amount=Decimal(str(amount)),
                description=description,
                reference_number=data.get('reference_number'),
                external_id=data.get('external_id')
            ))
            
            audit_log(
                actor=None,
                action='CREATE',
                target_model='VavirTransaction',
                target_pk=result.get('id'),
                metadata={'account_id': account_id, 'amount': str(amount), 'type': 'credit'}
            )
            
            return Response(result, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VavirDiscountView(APIView):
    """Aplicar descuento VAVIR (deprecated - VAVIR 2.0 no soporta descuentos directos)"""
    authentication_classes = [ServiceJWTAuthentication]
    
    def post(self, request):
        # VAVIR 2.0 no maneja descuentos - se hacen en checkout del portal
        return Response(
            {
                'error': 'Endpoint deprecado - VAVIR 2.0 no soporta descuentos directos',
                'message': 'Los descuentos se manejan en el checkout del portal antes de notificar pago'
            },
            status=status.HTTP_501_NOT_IMPLEMENTED
        )


class VavirHealthView(APIView):
    """Verificar salud del servicio VAVIR"""
    authentication_classes = [ServiceJWTAuthentication]
    
    def get(self, request):
        try:
            from core.vavir_client import check_vavir_health
            import asyncio
            
            # Ejecutar la verificación asíncrona
            result = asyncio.run(check_vavir_health())
            
            return Response(result, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ═══════════════════════════════════════════════════════════════════════
# ENDPOINT M2M: PORTALES → COCOGUM → VAVIR
# ═══════════════════════════════════════════════════════════════════════

class NotificarPagoPortalView(APIView):
    """
    Endpoint M2M para que los portales país notifiquen pagos verificados.
    
    FLUJO:
    1. Portal país recibe pago del cliente (pesos)
    2. Portal verifica el pago con banco (Nu Colombia, Nequi, etc.)
    3. Portal notifica a COCOGUM Central con este endpoint
    4. COCOGUM valida vendedor y comprador
    5. COCOGUM notifica a VAVIR para acreditar VAVIR al vendedor
    6. VAVIR acredita y responde
    7. COCOGUM responde al portal confirmando
    
    AUTENTICACIÓN: ServiceJWTAuthentication (Bearer token)
    
    REQUEST:
    {
        "cocogum_transaction_id": "CO-20250108-001234",  # ID único portal
        "vendedor_afiliado": "760033-0001-0123",  # CEP-EMIL-SEC
        "monto_cop": 25000.00,  # Pesos colombianos pagados
        "comprador_nombre": "Juan Pérez",
        "comprador_id": "CC-12345678",  # CC, CE, NIT, etc.
        "concepto": "Compra de pan artesanal x5 unidades",
        "banco_referencia": "Nu-REF-20250108-ABCD",  # Ref banco
        "pais_origen": "CO"  # Código país ISO
    }
    
    RESPONSE 200:
    {
        "status": "success",
        "cocogum_transaction_id": "CO-20250108-001234",
        "vavir_transaction_id": 42,
        "vendedor_afiliado": "760033-0001-0123",
        "vavir_acreditado": 5.0,  # 25000/5000 = 5 VAVIR
        "saldo_nuevo_vavir": 105.0,
        "equivalente_cop": 525000.0,
        "timestamp": "2025-01-08T15:30:45Z"
    }
    """
    
    authentication_classes = [ServiceJWTAuthentication]
    
    def post(self, request):
        # Validar campos obligatorios
        required_fields = [
            'cocogum_transaction_id', 
            'vendedor_afiliado', 
            'monto_cop', 
            'comprador_nombre',
            'comprador_id',
            'concepto'
        ]
        
        for field in required_fields:
            if not request.data.get(field):
                return Response(
                    {'error': f'Campo obligatorio faltante: {field}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Extraer datos
        cocogum_tx_id = request.data['cocogum_transaction_id']
        vendedor_afiliado = request.data['vendedor_afiliado']
        monto_cop = request.data['monto_cop']
        comprador_nombre = request.data['comprador_nombre']
        comprador_id = request.data['comprador_id']
        concepto = request.data['concepto']
        banco_ref = request.data.get('banco_referencia', 'N/A')
        pais = request.data.get('pais_origen', 'CO')
        
        # Validar formato numero_afiliado (CEP-EMIL-SEC)
        if not vendedor_afiliado or '-' not in vendedor_afiliado:
            return Response(
                {'error': 'Formato vendedor_afiliado inválido. Debe ser CEP-EMIL-SEC'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validar monto > 0
        try:
            monto_cop = float(monto_cop)
            if monto_cop <= 0:
                raise ValueError("Monto debe ser mayor a 0")
        except (ValueError, TypeError) as e:
            return Response(
                {'error': f'monto_cop inválido: {e}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Llamar a VAVIR para acreditar
        try:
            from core.vavir_client import credit_vavir_from_payment
            import asyncio
            from decimal import Decimal
            
            vavir_result = asyncio.run(
                credit_vavir_from_payment(
                    cocogum_tx_id=cocogum_tx_id,
                    vendedor_afiliado=vendedor_afiliado,
                    monto_cop=Decimal(str(monto_cop)),
                    comprador_nombre=comprador_nombre,
                    comprador_id=comprador_id,
                    concepto=concepto
                )
            )
            
            # Auditar operación
            audit_log(
                actor=None,
                action='VAVIR_CREDIT',
                target_model='Transaction',
                target_pk=cocogum_tx_id,
                metadata={
                    'vendedor': vendedor_afiliado,
                    'monto_cop': monto_cop,
                    'vavir_acreditado': vavir_result.get('vavir_acreditado'),
                    'banco_ref': banco_ref,
                    'pais': pais
                }
            )
            
            return Response({
                'status': 'success',
                'cocogum_transaction_id': cocogum_tx_id,
                'vavir_transaction_id': vavir_result.get('vavir_transaction_id'),
                'vendedor_afiliado': vendedor_afiliado,
                'vavir_acreditado': vavir_result.get('vavir_acreditado'),
                'saldo_nuevo_vavir': vavir_result.get('saldo_nuevo_vavir'),
                'equivalente_cop': vavir_result.get('equivalente_cop'),
                'timestamp': vavir_result.get('timestamp')
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            import structlog
            logger = structlog.get_logger()
            logger.error("Error acreditando VAVIR desde portal",
                        cocogum_tx_id=cocogum_tx_id,
                        vendedor=vendedor_afiliado,
                        error=str(e))
            return Response(
                {'error': f'Error procesando acreditación VAVIR: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
