"""
API para Sistema de Validación Cruzada
======================================

Endpoints para manejar validación desde canales EMPRODEM y Red
"""

from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.conf import settings
import json
import logging

from core.validation import (
    CrossValidationService, 
    ValidationChannel,
    TransactionValidation
)
from core.models import Participant
from api.auth import ServiceJWTAuthentication

logger = logging.getLogger(__name__)


@api_view(['POST'])
@authentication_classes([])
@permission_classes([])
@csrf_exempt
def validate_emprodem_transaction(request):
    """
    Endpoint para recibir validaciones desde EMPRODEM
    
    Requiere header X-Internal-Auth con INTERNAL_SHARED_TOKEN
    """
    # Verificar autenticación interna
    internal_token = request.headers.get('X-Internal-Auth')
    if internal_token != settings.INTERNAL_SHARED_TOKEN:
        return JsonResponse({
            'error': 'Token de autenticación interna inválido'
        }, status=401)
    
    try:
        data = json.loads(request.body) if isinstance(request.body, bytes) else request.data
        
        # Validar datos requeridos
        required_fields = ['transaction_id', 'cep_code', 'amount', 'timestamp']
        for field in required_fields:
            if field not in data:
                return JsonResponse({
                    'error': f'Campo requerido: {field}'
                }, status=400)
        
        transaction_id = data['transaction_id']
        cep_code = data['cep_code']
        
        # Buscar participante por CEP
        try:
            participant = Participant.objects.get(codigo_cep=cep_code)
        except Participant.DoesNotExist:
            return JsonResponse({
                'error': f'Participante con CEP {cep_code} no encontrado'
            }, status=404)
        
        # Registrar validación EMPRODEM
        validation = CrossValidationService.register_emprodem_validation(
            transaction_id=transaction_id,
            participant=participant,
            emprodem_data={
                'amount': data['amount'],
                'timestamp': data['timestamp'],
                'cep_code': cep_code,
                'emprodem_id': data.get('emprodem_id'),
                'additional_data': data.get('additional_data', {})
            }
        )
        
        logger.info(
            f"Validación EMPRODEM registrada: {transaction_id} "
            f"(CEP: {cep_code}, Estado: {validation.get_status_display()})"
        )
        
        response_data = {
            'transaction_id': transaction_id,
            'status': validation.status,
            'emprodem_validated': validation.emprodem_validated,
            'red_validated': validation.red_validated,
            'can_process': validation.can_process_transaction(),
            'is_blocked': validation.is_transaction_blocked()
        }
        
        # Si la transacción está pendiente de Red, incluir advertencia
        if not validation.red_validated:
            response_data['warning'] = (
                'Transacción pendiente de validación Red. '
                'No se procesará hasta recibir validación completa.'
            )
        
        return JsonResponse(response_data, status=200)
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'JSON inválido'}, status=400)
    except Exception as e:
        logger.error(f"Error en validación EMPRODEM: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


@api_view(['POST'])
@authentication_classes([ServiceJWTAuthentication])
@permission_classes([IsAuthenticated])
def validate_red_transaction(request):
    """
    Endpoint para recibir validaciones desde Red (Comercial/Técnica/Comunal)
    
    Requiere JWT de servicio válido
    """
    try:
        data = request.data
        
        # Validar datos requeridos
        required_fields = ['transaction_id', 'numero_afiliado', 'amount', 'red_type']
        for field in required_fields:
            if field not in data:
                return Response({
                    'error': f'Campo requerido: {field}'
                }, status=status.HTTP_400_BAD_REQUEST)
        
        transaction_id = data['transaction_id']
        numero_afiliado = data['numero_afiliado']
        red_type = data['red_type']
        
        # Validar tipo de red
        if red_type not in [choice.value for choice in ValidationChannel]:
            return Response({
                'error': f'Tipo de red inválido: {red_type}'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Buscar participante por número de afiliado
        try:
            participant = Participant.objects.get(numero_afiliado=numero_afiliado)
        except Participant.DoesNotExist:
            return Response({
                'error': f'Participante {numero_afiliado} no encontrado'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Registrar validación Red
        validation = CrossValidationService.register_red_validation(
            transaction_id=transaction_id,
            participant=participant,
            red_channel=red_type,
            red_data={
                'amount': data['amount'],
                'timestamp': data.get('timestamp'),
                'numero_afiliado': numero_afiliado,
                'red_type': red_type,
                'red_node_id': data.get('red_node_id'),
                'validation_data': data.get('validation_data', {})
            }
        )
        
        logger.info(
            f"Validación Red registrada: {transaction_id} "
            f"(Afiliado: {numero_afiliado}, Red: {red_type}, Estado: {validation.get_status_display()})"
        )
        
        response_data = {
            'transaction_id': transaction_id,
            'status': validation.status,
            'emprodem_validated': validation.emprodem_validated,
            'red_validated': validation.red_validated,
            'can_process': validation.can_process_transaction(),
            'is_blocked': validation.is_transaction_blocked()
        }
        
        # Si ambas validaciones están completas, verificar consistencia
        if validation.emprodem_validated and validation.red_validated:
            is_consistent, error_msg = CrossValidationService.validate_transaction_consistency(
                transaction_id
            )
            response_data['consistency_check'] = {
                'is_consistent': is_consistent,
                'error_message': error_msg
            }
        
        return Response(response_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error en validación Red: {str(e)}")
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@authentication_classes([ServiceJWTAuthentication])
@permission_classes([IsAuthenticated])
def get_transaction_validation_status(request, transaction_id):
    """
    Consulta estado de validación de transacción específica
    """
    try:
        validation = TransactionValidation.objects.get(
            transaction_id=transaction_id
        )
        
        response_data = {
            'transaction_id': transaction_id,
            'participant': {
                'numero_afiliado': validation.participant.numero_afiliado,
                'codigo_cep': validation.participant.codigo_cep,
                'nombre': validation.participant.nombres
            },
            'status': validation.status,
            'status_display': validation.get_status_display(),
            'emprodem_validated': validation.emprodem_validated,
            'emprodem_timestamp': validation.emprodem_timestamp,
            'red_validated': validation.red_validated,
            'red_timestamp': validation.red_timestamp,
            'red_channel': validation.red_channel,
            'can_process': validation.can_process_transaction(),
            'is_blocked': validation.is_transaction_blocked(),
            'created_at': validation.created_at,
            'updated_at': validation.updated_at
        }
        
        # Incluir información de discrepancia si existe
        if validation.discrepancy_reason:
            response_data['discrepancy'] = {
                'reason': validation.discrepancy_reason,
                'resolution_notes': validation.resolution_notes,
                'resolved_by': validation.resolved_by,
                'resolved_at': validation.resolved_at,
                'time_since_discrepancy': validation.time_since_discrepancy()
            }
        
        return Response(response_data, status=status.HTTP_200_OK)
        
    except TransactionValidation.DoesNotExist:
        return Response({
            'error': 'Transacción no encontrada'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"Error consultando validación: {str(e)}")
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@authentication_classes([ServiceJWTAuthentication])
@permission_classes([IsAuthenticated])
def get_pending_validations(request):
    """
    Lista transacciones pendientes de validación
    """
    try:
        hours_old = int(request.GET.get('hours_old', 1))
        pending_validations = CrossValidationService.get_pending_validations(hours_old)
        
        data = []
        for validation in pending_validations:
            data.append({
                'transaction_id': validation.transaction_id,
                'participant_afiliado': validation.participant.numero_afiliado,
                'status': validation.status,
                'status_display': validation.get_status_display(),
                'emprodem_validated': validation.emprodem_validated,
                'red_validated': validation.red_validated,
                'created_at': validation.created_at,
                'hours_pending': (validation.updated_at - validation.created_at).total_seconds() / 3600
            })
        
        return Response({
            'count': len(data),
            'hours_old_filter': hours_old,
            'pending_validations': data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error obteniendo validaciones pendientes: {str(e)}")
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@authentication_classes([ServiceJWTAuthentication])
@permission_classes([IsAuthenticated])
def get_blocked_transactions(request):
    """
    Lista transacciones bloqueadas por discrepancias
    """
    try:
        blocked_transactions = CrossValidationService.get_blocked_transactions()
        
        data = []
        for validation in blocked_transactions:
            data.append({
                'transaction_id': validation.transaction_id,
                'participant_afiliado': validation.participant.numero_afiliado,
                'status': validation.status,
                'status_display': validation.get_status_display(),
                'discrepancy_reason': validation.discrepancy_reason,
                'created_at': validation.created_at,
                'updated_at': validation.updated_at,
                'time_since_discrepancy': validation.time_since_discrepancy()
            })
        
        return Response({
            'count': len(data),
            'blocked_transactions': data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error obteniendo transacciones bloqueadas: {str(e)}")
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@authentication_classes([ServiceJWTAuthentication])
@permission_classes([IsAuthenticated])
def resolve_discrepancy(request, transaction_id):
    """
    Resuelve discrepancia manualmente (solo administradores)
    """
    try:
        data = request.data
        
        if 'resolution_notes' not in data:
            return Response({
                'error': 'Campo requerido: resolution_notes'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # TODO: Verificar permisos de administrador
        resolved_by = request.user.username if hasattr(request.user, 'username') else 'admin'
        
        validation = CrossValidationService.resolve_discrepancy(
            transaction_id=transaction_id,
            resolution_notes=data['resolution_notes'],
            resolved_by=resolved_by
        )
        
        logger.info(f"Discrepancia resuelta: {transaction_id} por {resolved_by}")
        
        return Response({
            'transaction_id': transaction_id,
            'status': validation.status,
            'resolution_notes': validation.resolution_notes,
            'resolved_by': validation.resolved_by,
            'resolved_at': validation.resolved_at
        }, status=status.HTTP_200_OK)
        
    except TransactionValidation.DoesNotExist:
        return Response({
            'error': 'Transacción no encontrada'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"Error resolviendo discrepancia: {str(e)}")
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)