from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
import os
import requests
import logging
from datetime import datetime
from .serializers import VavirTransactionRequestSerializer

# Importa los modelos necesarios de otras apps para la verificación
from core.models import Participant
# from api.models import BilleteraVavir  # Eliminado - ahora se gestiona en microservicio VAVIR

logger = logging.getLogger(__name__)

# Configuración VAVIR
VAVIR_API_URL = getattr(settings, 'VAVIR_API_URL', 'http://localhost:9001')
VAVIR_ADMIN_USER = getattr(settings, 'VAVIR_ADMIN_USER', 'admin_vavir')
VAVIR_ADMIN_PASSWORD = getattr(settings, 'VAVIR_ADMIN_PASSWORD', 'changeme_vavir_2025')


def is_superuser(user):
    """Verificar que el usuario es superusuario"""
    return user.is_authenticated and user.is_superuser


def get_admin_token():
    """Obtener token de administrador VAVIR desde el backend (sin exponer en frontend)"""
    try:
        response = requests.post(
            f"{VAVIR_API_URL}/auth/admin/login",
            json={
                "username": VAVIR_ADMIN_USER,
                "password": VAVIR_ADMIN_PASSWORD
            },
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            return data.get('access_token')
        else:
            logger.error(f"Error obteniendo token admin VAVIR: {response.status_code}")
            return None
            
    except Exception as e:
        logger.error(f"Error conectando con VAVIR para autenticación: {e}")
        return None


class CertifyAndForwardVavirTransactionView(APIView):
    """
    Endpoint principal que cumple el rol de verificación de cocogum_central.
    Recibe, verifica y transfiere la solicitud al microservicio Vavir.
    """
    def post(self, request, *args, **kwargs):
        # 1. Validar los datos de entrada usando el serializador
        serializer = VavirTransactionRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        validated_data = serializer.validated_data
        user_id = validated_data.get('user_id')
        amount_to_transact = validated_data.get('amount')

        # 2. Lógica de Certificación (Acceso a la DB de cocogum_central)
        # Esta es la lógica de negocio clave que describiste.
        try:
            # a) Verificar la ficha única de cada usuario (Participant)
            participant = Participant.objects.get(codigo_global=user_id)
            if not participant.estado_activo:
                return Response({"error": "Usuario inactivo."}, status=status.HTTP_403_FORBIDDEN)

            # b) Verificar las Vavir en su posesión
            # NOTA: Ahora se maneja en el microservicio VAVIR independiente
            # La verificación de saldo se hace en el microservicio FastAPI
            
            # c) Verificar su token (manejado por la clase de autenticación)
            
            print(f"CERTIFICACIÓN EXITOSA: Usuario '{user_id}' verificado en Django Central.")

        except Participant.DoesNotExist:
            return Response({"error": f"Usuario con ID '{user_id}' no encontrado."}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": f"Error interno de certificación: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # 3. Transferir la solicitud al microservicio Vavir
        vavir_service_url = os.environ.get('VAVIR_API_URL')
        if not vavir_service_url:
            return Response({"error": "El microservicio Vavir no está configurado."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        print(f"TRANSFERENCIA: Enviando petición a {vavir_service_url}...")
        try:
            # Llamada real al otro contenedor/microservicio
            response = requests.post(f"{vavir_service_url}/execute-transaction", json=validated_data, timeout=10)
            response.raise_for_status() # Lanza un error para códigos 4xx/5xx
            
            return Response(response.json(), status=response.status_code)

        except requests.exceptions.RequestException as e:
            print(f"ERROR: No se pudo conectar con el microservicio Vavir: {e}")
            return Response({"error": "No se pudo comunicar con el servicio de Vavir."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


# ==================== VISTAS DE ADMINISTRACIÓN WEB ====================

@login_required
@user_passes_test(is_superuser, login_url='/admin/login/')
def panel_control(request):
    """Panel de control principal VAVIR - Solo superusuarios"""
    
    # Obtener token admin en el backend (nunca se envía al navegador)
    admin_token = get_admin_token()
    
    if not admin_token:
        messages.error(request, "No se pudo conectar con el sistema VAVIR")
        return render(request, 'vavir/error.html', {
            'error': 'Sistema VAVIR no disponible'
        })
    
    try:
        # Obtener estadísticas usando el token del backend
        stats_response = requests.get(
            f"{VAVIR_API_URL}/admin/stats",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        stats = stats_response.json() if stats_response.status_code == 200 else {}
        
        # Obtener transacciones recientes
        transactions_response = requests.get(
            f"{VAVIR_API_URL}/admin/transactions/recent?limit=20",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        recent_transactions = transactions_response.json() if transactions_response.status_code == 200 else []
        
        # Obtener transacciones fallidas
        failed_response = requests.get(
            f"{VAVIR_API_URL}/admin/transactions/failed?limit=10",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        failed_transactions = failed_response.json() if failed_response.status_code == 200 else []
        
        context = {
            'title': 'Panel de Control VAVIR',
            'stats': stats,
            'recent_transactions': recent_transactions,
            'failed_transactions': failed_transactions,
            'user': request.user,
            'timestamp': datetime.now(),
        }
        
        return render(request, 'vavir/panel_control.html', context)
        
    except Exception as e:
        logger.error(f"Error en panel de control VAVIR: {e}")
        messages.error(request, f"Error cargando datos: {str(e)}")
        return render(request, 'vavir/error.html', {'error': str(e)})


@login_required
@user_passes_test(is_superuser)
def gestionar_cuentas(request):
    """Vista para gestionar cuentas VAVIR"""
    
    admin_token = get_admin_token()
    if not admin_token:
        messages.error(request, "No se pudo conectar con VAVIR")
        return redirect('vavir:panel_control')
    
    try:
        # Obtener lista de cuentas
        response = requests.get(
            f"{VAVIR_API_URL}/admin/accounts?limit=100",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=15
        )
        
        if response.status_code == 200:
            data = response.json()
            accounts = data.get('accounts', [])
            total = data.get('total', 0)
        else:
            accounts = []
            total = 0
            messages.warning(request, "No se pudieron cargar las cuentas")
        
        context = {
            'title': 'Gestión de Cuentas VAVIR',
            'accounts': accounts,
            'total': total,
        }
        
        return render(request, 'vavir/cuentas.html', context)
        
    except Exception as e:
        logger.error(f"Error gestionando cuentas: {e}")
        messages.error(request, f"Error: {str(e)}")
        return redirect('vavir:panel_control')


@login_required
@user_passes_test(is_superuser)
@csrf_exempt
@require_http_methods(["POST"])
def crear_cuenta(request):
    """Crear nueva cuenta VAVIR"""
    
    admin_token = get_admin_token()
    if not admin_token:
        return JsonResponse({'error': 'No se pudo autenticar'}, status=500)
    
    try:
        import json
        data = json.loads(request.body)
        
        affiliate_number = data.get('affiliate_number')
        initial_balance = float(data.get('initial_balance', 0.0))
        
        if not affiliate_number:
            return JsonResponse({'error': 'Número de afiliado requerido'}, status=400)
        
        # Crear cuenta en VAVIR
        response = requests.post(
            f"{VAVIR_API_URL}/admin/accounts/create",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "affiliate_number": affiliate_number,
                "initial_balance": initial_balance
            },
            timeout=15
        )
        
        if response.status_code in [200, 201]:
            result = response.json()
            logger.info(f"Cuenta VAVIR creada por {request.user.username}: {affiliate_number}")
            return JsonResponse({
                'success': True,
                'message': 'Cuenta creada exitosamente',
                'account': result
            })
        else:
            error_detail = response.json().get('detail', 'Error desconocido')
            return JsonResponse({
                'error': error_detail
            }, status=response.status_code)
        
    except Exception as e:
        logger.error(f"Error creando cuenta VAVIR: {e}")
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@user_passes_test(is_superuser)
@csrf_exempt
@require_http_methods(["POST"])
def procesar_pago(request):
    """Procesar pago/transferencia entre cuentas VAVIR"""
    
    admin_token = get_admin_token()
    if not admin_token:
        return JsonResponse({'error': 'No se pudo autenticar'}, status=500)
    
    try:
        import json
        data = json.loads(request.body)
        
        from_account = data.get('from_account')
        to_account = data.get('to_account')
        amount = float(data.get('amount', 0))
        description = data.get('description', 'Pago administrativo')
        
        if not all([from_account, to_account, amount > 0]):
            return JsonResponse({'error': 'Datos incompletos'}, status=400)
        
        # Procesar pago en VAVIR
        response = requests.post(
            f"{VAVIR_API_URL}/admin/payments/process",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "from_account_id": from_account,
                "to_account_id": to_account,
                "amount": amount,
                "description": description,
                "admin_user": request.user.username
            },
            timeout=30
        )
        
        if response.status_code in [200, 201]:
            result = response.json()
            logger.critical(
                f"Pago procesado por admin {request.user.username}: "
                f"{from_account} -> {to_account}, monto: {amount}"
            )
            return JsonResponse({
                'success': True,
                'message': 'Pago procesado exitosamente',
                'transaction': result
            })
        else:
            return JsonResponse({
                'error': response.json().get('detail', 'Error procesando pago')
            }, status=response.status_code)
        
    except Exception as e:
        logger.error(f"Error procesando pago: {e}")
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@user_passes_test(is_superuser)
def monitor_transacciones(request):
    """Monitor de transacciones en tiempo real"""
    
    admin_token = get_admin_token()
    if not admin_token:
        messages.error(request, "No se pudo conectar con VAVIR")
        return redirect('vavir:panel_control')
    
    try:
        # Obtener transacciones recientes
        recent_response = requests.get(
            f"{VAVIR_API_URL}/admin/transactions/recent?limit=50",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        # Obtener transacciones fallidas
        failed_response = requests.get(
            f"{VAVIR_API_URL}/admin/transactions/failed?limit=20",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        context = {
            'title': 'Monitor de Transacciones VAVIR',
            'recent_transactions': recent_response.json() if recent_response.status_code == 200 else [],
            'failed_transactions': failed_response.json() if failed_response.status_code == 200 else [],
        }
        
        return render(request, 'vavir/monitor.html', context)
        
    except Exception as e:
        logger.error(f"Error en monitor de transacciones: {e}")
        messages.error(request, f"Error: {str(e)}")
        return redirect('vavir:panel_control')


@login_required
@user_passes_test(is_superuser)
@require_http_methods(["GET"])
def estado_sistema(request):
    """Verificar estado del sistema VAVIR (API JSON)"""
    
    admin_token = get_admin_token()
    if not admin_token:
        return JsonResponse({
            'status': 'error',
            'message': 'No se pudo autenticar con VAVIR'
        }, status=500)
    
    try:
        # Health check detallado
        response = requests.get(
            f"{VAVIR_API_URL}/admin/health/detailed",
            headers={"Authorization": f"Bearer {admin_token}"},
            timeout=10
        )
        
        if response.status_code == 200:
            return JsonResponse(response.json())
        else:
            return JsonResponse({
                'status': 'unhealthy',
                'message': 'Sistema VAVIR no responde correctamente'
            }, status=response.status_code)
        
    except Exception as e:
        logger.error(f"Error verificando estado VAVIR: {e}")
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)


