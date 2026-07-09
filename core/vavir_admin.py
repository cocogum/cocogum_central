from django.contrib import admin
from django.urls import path, include
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import json
import requests
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

def is_admin000(user):
    """Verificar si el usuario es admin000"""
    return user.is_authenticated and user.username == 'admin000' and user.is_superuser

@login_required
@user_passes_test(is_admin000, login_url='/admin/login/')
def vavir_control_panel(request):
    """Panel de control principal para VAVIR - Solo Admin000"""
    
    # Obtener estadísticas básicas del stack VAVIR
    context = {
        'title': 'Panel de Control VAVIR - Admin000',
        'user': request.user,
        'timestamp': datetime.now(),
    }
    
    try:
        # Intentar obtener estadísticas de VAVIR
        vavir_stats = get_vavir_statistics()
        context.update(vavir_stats)
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas VAVIR: {e}")
        context['error'] = "No se pudieron obtener las estadísticas de VAVIR"
    
    return render(request, 'admin/vavir_control_panel.html', context)

@login_required
@user_passes_test(is_admin000)
@require_http_methods(["GET"])
def vavir_system_status(request):
    """Obtener estado del sistema VAVIR"""
    
    try:
        # Verificar servicios VAVIR
        auth_service_status = check_service_health('http://localhost:9002/health')
        vavir_service_status = check_service_health('http://localhost:9001/health')
        gateway_status = check_service_health('https://localhost/health', verify_ssl=False)
        
        status_data = {
            'timestamp': datetime.now().isoformat(),
            'services': {
                'auth_service': auth_service_status,
                'vavir_service': vavir_service_status,
                'api_gateway': gateway_status,
            },
            'overall_status': 'healthy' if all([
                auth_service_status['status'] == 'healthy',
                vavir_service_status['status'] == 'healthy',
                gateway_status['status'] == 'healthy'
            ]) else 'degraded'
        }
        
        return JsonResponse(status_data)
        
    except Exception as e:
        logger.error(f"Error verificando estado VAVIR: {e}")
        return JsonResponse({
            'error': str(e),
            'overall_status': 'error',
            'timestamp': datetime.now().isoformat()
        }, status=500)

@login_required
@user_passes_test(is_admin000)
@csrf_exempt
@require_http_methods(["POST"])
def vavir_emergency_action(request):
    """Ejecutar acciones de emergencia en VAVIR"""
    
    try:
        data = json.loads(request.body)
        action = data.get('action')
        
        if action == 'restart_auth_service':
            result = execute_docker_command('docker-compose -f docker-compose.vavir.yml restart auth-service')
            
        elif action == 'restart_vavir_service':
            result = execute_docker_command('docker-compose -f docker-compose.vavir.yml restart vavir')
            
        elif action == 'restart_gateway':
            result = execute_docker_command('docker-compose -f docker-compose.vavir.yml restart vavir-gateway')
            
        elif action == 'backup_vavir':
            result = execute_docker_command('./backup_vavir.sh --db-only')
            
        elif action == 'check_logs':
            service = data.get('service', 'vavir')
            result = execute_docker_command(f'docker-compose -f docker-compose.vavir.yml logs --tail=50 {service}')
            
        else:
            return JsonResponse({'error': 'Acción no válida'}, status=400)
        
        # Log de auditoría
        logger.warning(f"Admin000 ejecutó acción de emergencia VAVIR: {action} - Usuario: {request.user.username}")
        
        return JsonResponse({
            'success': True,
            'action': action,
            'result': result,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error ejecutando acción de emergencia VAVIR: {e}")
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@user_passes_test(is_admin000)
def vavir_transaction_monitor(request):
    """Monitor de transacciones VAVIR en tiempo real"""
    
    try:
        # Obtener transacciones recientes de VAVIR
        recent_transactions = get_recent_vavir_transactions()
        failed_transactions = get_failed_vavir_transactions()
        
        context = {
            'title': 'Monitor de Transacciones VAVIR',
            'recent_transactions': recent_transactions,
            'failed_transactions': failed_transactions,
            'timestamp': datetime.now(),
        }
        
        return render(request, 'admin/vavir_transaction_monitor.html', context)
        
    except Exception as e:
        logger.error(f"Error en monitor de transacciones: {e}")
        context = {
            'title': 'Monitor de Transacciones VAVIR',
            'error': str(e),
            'timestamp': datetime.now(),
        }
        return render(request, 'admin/vavir_transaction_monitor.html', context)

@login_required
@user_passes_test(is_admin000)
@csrf_exempt
@require_http_methods(["POST"])
def vavir_manual_intervention(request):
    """Intervención manual en transacciones VAVIR"""
    
    try:
        data = json.loads(request.body)
        transaction_id = data.get('transaction_id')
        action = data.get('action')  # 'retry', 'cancel', 'force_complete'
        notes = data.get('notes', '')
        
        if not transaction_id or not action:
            return JsonResponse({'error': 'ID de transacción y acción requeridos'}, status=400)
        
        # Ejecutar intervención según el tipo
        if action == 'retry':
            result = retry_vavir_transaction(transaction_id)
        elif action == 'cancel':
            result = cancel_vavir_transaction(transaction_id, notes)
        elif action == 'force_complete':
            result = force_complete_vavir_transaction(transaction_id, notes)
        else:
            return JsonResponse({'error': 'Acción no válida'}, status=400)
        
        # Log de auditoría crítica
        logger.critical(f"INTERVENCIÓN MANUAL VAVIR - Admin000: {request.user.username} - Transacción: {transaction_id} - Acción: {action} - Notas: {notes}")
        
        return JsonResponse({
            'success': True,
            'transaction_id': transaction_id,
            'action': action,
            'result': result,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error en intervención manual: {e}")
        return JsonResponse({'error': str(e)}, status=500)

# Funciones helper

def check_service_health(url, verify_ssl=True):
    """Verificar salud de un servicio"""
    try:
        response = requests.get(url, timeout=10, verify=verify_ssl)
        if response.status_code == 200:
            return {
                'status': 'healthy',
                'response_time': response.elapsed.total_seconds(),
                'last_check': datetime.now().isoformat()
            }
        else:
            return {
                'status': 'unhealthy',
                'status_code': response.status_code,
                'last_check': datetime.now().isoformat()
            }
    except Exception as e:
        return {
            'status': 'error',
            'error': str(e),
            'last_check': datetime.now().isoformat()
        }

def get_vavir_statistics():
    """Obtener estadísticas del sistema VAVIR"""
    try:
        # Hacer llamadas a los servicios VAVIR para obtener estadísticas
        auth_stats = requests.get('http://localhost:9002/admin/stats', timeout=10).json()
        vavir_stats = requests.get('http://localhost:9001/admin/stats', timeout=10).json()
        
        return {
            'auth_service_stats': auth_stats,
            'vavir_service_stats': vavir_stats,
            'last_updated': datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas: {e}")
        return {
            'error': str(e),
            'last_updated': datetime.now().isoformat()
        }

def execute_docker_command(command):
    """Ejecutar comando Docker de forma segura"""
    import subprocess
    try:
        result = subprocess.run(
            command.split(),
            capture_output=True,
            text=True,
            timeout=60
        )
        return {
            'success': result.returncode == 0,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'returncode': result.returncode
        }
    except subprocess.TimeoutExpired:
        return {
            'success': False,
            'error': 'Comando agotó tiempo de espera',
            'timeout': True
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

def get_recent_vavir_transactions():
    """Obtener transacciones recientes de VAVIR"""
    try:
        response = requests.get('http://localhost:9001/admin/transactions/recent', timeout=10)
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error obteniendo transacciones recientes: {e}")
        return []

def get_failed_vavir_transactions():
    """Obtener transacciones fallidas de VAVIR"""
    try:
        response = requests.get('http://localhost:9001/admin/transactions/failed', timeout=10)
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error obteniendo transacciones fallidas: {e}")
        return []

def retry_vavir_transaction(transaction_id):
    """Reintentar una transacción VAVIR"""
    try:
        response = requests.post(
            f'http://localhost:9001/admin/transactions/{transaction_id}/retry',
            timeout=30
        )
        return response.json()
    except Exception as e:
        return {'error': str(e)}

def cancel_vavir_transaction(transaction_id, notes):
    """Cancelar una transacción VAVIR"""
    try:
        response = requests.post(
            f'http://localhost:9001/admin/transactions/{transaction_id}/cancel',
            json={'notes': notes},
            timeout=30
        )
        return response.json()
    except Exception as e:
        return {'error': str(e)}

def force_complete_vavir_transaction(transaction_id, notes):
    """Forzar completar una transacción VAVIR"""
    try:
        response = requests.post(
            f'http://localhost:9001/admin/transactions/{transaction_id}/force-complete',
            json={'notes': notes},
            timeout=30
        )
        return response.json()
    except Exception as e:
        return {'error': str(e)}