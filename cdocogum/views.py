from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth import authenticate, login
import json
import requests
from datetime import datetime, timedelta
import logging
import hashlib

logger = logging.getLogger(__name__)

# Password específico para acceso a cdocogum
CDOCOGUM_PASSWORD = "00++Gej++031954++gum"

def verify_cdocogum_access(request):
    """Verificar acceso a cdocogum con password específico"""
    # Verificar si ya está autenticado en la sesión
    if request.session.get('cdocogum_authenticated'):
        return True
    
    # Verificar password en POST
    if request.method == 'POST':
        password = request.POST.get('cdocogum_password', '')
        if password == CDOCOGUM_PASSWORD:
            request.session['cdocogum_authenticated'] = True
            request.session['cdocogum_auth_time'] = datetime.now().timestamp()
            return True
    
    return False

def cdocogum_auth_required(view_func):
    """Decorador para requerir autenticación cdocogum"""
    def wrapper(request, *args, **kwargs):
        # Verificar si la sesión ha expirado (4 horas)
        auth_time = request.session.get('cdocogum_auth_time')
        if auth_time and (datetime.now().timestamp() - auth_time) > 14400:  # 4 horas
            request.session.pop('cdocogum_authenticated', None)
            request.session.pop('cdocogum_auth_time', None)
        
        if not verify_cdocogum_access(request):
            return render(request, 'cdocogum/login.html', {
                'title': 'Acceso Restringido - CDOCOGUM',
                'error': 'Acceso denegado' if request.method == 'POST' else None
            })
        
        return view_func(request, *args, **kwargs)
    return wrapper

@cdocogum_auth_required
def cdocogum_dashboard(request):
    """Dashboard principal de CDOCOGUM"""
    
    context = {
        'title': 'Panel de Control VAVIR - CDOCOGUM',
        'timestamp': datetime.now(),
        'session_time': request.session.get('cdocogum_auth_time'),
    }
    
    try:
        # Obtener estadísticas básicas del stack VAVIR
        vavir_stats = get_vavir_statistics()
        context.update(vavir_stats)
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas VAVIR en CDOCOGUM: {e}")
        context['error'] = "No se pudieron obtener las estadísticas de VAVIR"
    
    return render(request, 'cdocogum/dashboard.html', context)

@cdocogum_auth_required
@require_http_methods(["GET"])
def cdocogum_system_status(request):
    """Obtener estado del sistema VAVIR para CDOCOGUM"""
    
    try:
        # Verificar servicios VAVIR
        auth_service_status = check_service_health('http://localhost:9002/health')
        vavir_service_status = check_service_health('http://localhost:9001/health')
        gateway_status = check_service_health('https://localhost/health', verify_ssl=False)
        
        # Verificar conectividad con COCOGUM Central
        central_status = check_service_health('http://localhost:8000/api/health/')
        
        status_data = {
            'timestamp': datetime.now().isoformat(),
            'services': {
                'auth_service': auth_service_status,
                'vavir_service': vavir_service_status,
                'api_gateway': gateway_status,
                'cocogum_central': central_status,
            },
            'overall_status': 'healthy' if all([
                auth_service_status['status'] == 'healthy',
                vavir_service_status['status'] == 'healthy',
                gateway_status['status'] == 'healthy'
            ]) else 'degraded'
        }
        
        return JsonResponse(status_data)
        
    except Exception as e:
        logger.error(f"Error verificando estado VAVIR en CDOCOGUM: {e}")
        return JsonResponse({
            'error': str(e),
            'overall_status': 'error',
            'timestamp': datetime.now().isoformat()
        }, status=500)

@cdocogum_auth_required
@csrf_exempt
@require_http_methods(["POST"])
def cdocogum_emergency_action(request):
    """Ejecutar acciones de emergencia en VAVIR desde CDOCOGUM"""
    
    try:
        data = json.loads(request.body)
        action = data.get('action')
        
        # Log crítico de acceso
        logger.critical(f"CDOCOGUM - Acción de emergencia solicitada: {action} - IP: {request.META.get('REMOTE_ADDR')} - Timestamp: {datetime.now()}")
        
        if action == 'restart_auth_service':
            result = execute_docker_command('docker-compose -f docker-compose.vavir.yml restart auth-service')
            
        elif action == 'restart_vavir_service':
            result = execute_docker_command('docker-compose -f docker-compose.vavir.yml restart vavir')
            
        elif action == 'restart_gateway':
            result = execute_docker_command('docker-compose -f docker-compose.vavir.yml restart vavir-gateway')
        
        elif action == 'restart_all_vavir':
            result = execute_docker_command('docker-compose -f docker-compose.vavir.yml restart')
            
        elif action == 'backup_vavir_emergency':
            result = execute_docker_command('./backup_vavir.sh --db-only')
            
        elif action == 'check_vavir_logs':
            service = data.get('service', 'vavir')
            result = execute_docker_command(f'docker-compose -f docker-compose.vavir.yml logs --tail=100 {service}')
            
        elif action == 'force_vavir_health_check':
            result = force_vavir_health_check()
            
        elif action == 'emergency_stop_vavir':
            result = execute_docker_command('docker-compose -f docker-compose.vavir.yml stop')
            
        elif action == 'emergency_start_vavir':
            result = execute_docker_command('docker-compose -f docker-compose.vavir.yml up -d')
            
        else:
            return JsonResponse({'error': 'Acción no válida'}, status=400)
        
        # Log de auditoría crítica
        logger.critical(f"CDOCOGUM - Acción ejecutada: {action} - Resultado: {result.get('success', False)} - IP: {request.META.get('REMOTE_ADDR')}")
        
        return JsonResponse({
            'success': True,
            'action': action,
            'result': result,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error ejecutando acción de emergencia en CDOCOGUM: {e}")
        return JsonResponse({'error': str(e)}, status=500)

@cdocogum_auth_required
def cdocogum_transaction_monitor(request):
    """Monitor avanzado de transacciones VAVIR para CDOCOGUM"""
    
    try:
        # Obtener datos más detallados para CDOCOGUM
        recent_transactions = get_recent_vavir_transactions()
        failed_transactions = get_failed_vavir_transactions()
        pending_transactions = get_pending_vavir_transactions()
        suspicious_transactions = get_suspicious_vavir_transactions()
        
        context = {
            'title': 'Monitor Avanzado de Transacciones - CDOCOGUM',
            'recent_transactions': recent_transactions,
            'failed_transactions': failed_transactions,
            'pending_transactions': pending_transactions,
            'suspicious_transactions': suspicious_transactions,
            'timestamp': datetime.now(),
        }
        
        return render(request, 'cdocogum/transaction_monitor.html', context)
        
    except Exception as e:
        logger.error(f"Error en monitor de transacciones CDOCOGUM: {e}")
        context = {
            'title': 'Monitor de Transacciones - CDOCOGUM',
            'error': str(e),
            'timestamp': datetime.now(),
        }
        return render(request, 'cdocogum/transaction_monitor.html', context)

@cdocogum_auth_required
@csrf_exempt
@require_http_methods(["POST"])
def cdocogum_manual_intervention(request):
    """Intervención manual crítica en transacciones VAVIR"""
    
    try:
        data = json.loads(request.body)
        transaction_id = data.get('transaction_id')
        action = data.get('action')
        notes = data.get('notes', '')
        force = data.get('force', False)  # Permite forzar acciones críticas
        
        if not transaction_id or not action:
            return JsonResponse({'error': 'ID de transacción y acción requeridos'}, status=400)
        
        # Log crítico de intervención
        logger.critical(f"CDOCOGUM - INTERVENCIÓN MANUAL CRÍTICA - Transacción: {transaction_id} - Acción: {action} - Force: {force} - Notas: {notes} - IP: {request.META.get('REMOTE_ADDR')}")
        
        # Ejecutar intervención según el tipo
        if action == 'retry_transaction':
            result = retry_vavir_transaction(transaction_id)
        elif action == 'cancel_transaction':
            result = cancel_vavir_transaction(transaction_id, notes)
        elif action == 'force_complete_transaction':
            result = force_complete_vavir_transaction(transaction_id, notes)
        elif action == 'freeze_transaction':
            result = freeze_vavir_transaction(transaction_id, notes)
        elif action == 'investigate_transaction':
            result = flag_transaction_for_investigation(transaction_id, notes)
        elif action == 'emergency_rollback' and force:
            result = emergency_rollback_transaction(transaction_id, notes)
        else:
            return JsonResponse({'error': 'Acción no válida o no autorizada'}, status=400)
        
        return JsonResponse({
            'success': True,
            'transaction_id': transaction_id,
            'action': action,
            'result': result,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error en intervención manual CDOCOGUM: {e}")
        return JsonResponse({'error': str(e)}, status=500)

@cdocogum_auth_required
def cdocogum_security_monitor(request):
    """Monitor de seguridad específico para CDOCOGUM"""
    
    try:
        # Obtener eventos de seguridad
        security_events = get_vavir_security_events()
        failed_auth_attempts = get_failed_auth_attempts()
        suspicious_patterns = detect_suspicious_patterns()
        
        context = {
            'title': 'Monitor de Seguridad VAVIR - CDOCOGUM',
            'security_events': security_events,
            'failed_auth_attempts': failed_auth_attempts,
            'suspicious_patterns': suspicious_patterns,
            'timestamp': datetime.now(),
        }
        
        return render(request, 'cdocogum/security_monitor.html', context)
        
    except Exception as e:
        logger.error(f"Error en monitor de seguridad CDOCOGUM: {e}")
        context = {
            'title': 'Monitor de Seguridad - CDOCOGUM',
            'error': str(e),
            'timestamp': datetime.now(),
        }
        return render(request, 'cdocogum/security_monitor.html', context)

def cdocogum_logout(request):
    """Cerrar sesión de CDOCOGUM"""
    request.session.pop('cdocogum_authenticated', None)
    request.session.pop('cdocogum_auth_time', None)
    
    logger.info(f"CDOCOGUM - Sesión cerrada - IP: {request.META.get('REMOTE_ADDR')}")
    
    return redirect('/cdocogum/')

# Funciones helper específicas para CDOCOGUM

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
    """Obtener estadísticas avanzadas del sistema VAVIR"""
    try:
        auth_stats = requests.get('http://localhost:9002/admin/stats', timeout=10).json()
        vavir_stats = requests.get('http://localhost:9001/admin/stats', timeout=10).json()
        
        return {
            'auth_service_stats': auth_stats,
            'vavir_service_stats': vavir_stats,
            'last_updated': datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas VAVIR: {e}")
        return {
            'error': str(e),
            'last_updated': datetime.now().isoformat()
        }

def execute_docker_command(command):
    """Ejecutar comando Docker de forma segura para CDOCOGUM"""
    import subprocess
    try:
        result = subprocess.run(
            command.split(),
            capture_output=True,
            text=True,
            timeout=120,  # Más tiempo para operaciones críticas
            cwd='/home/cocogum_central/cocogum_central'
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
    """Obtener transacciones recientes con más detalle"""
    try:
        response = requests.get('http://localhost:9001/admin/transactions/recent?limit=50', timeout=10)
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error obteniendo transacciones recientes: {e}")
        return []

def get_failed_vavir_transactions():
    """Obtener transacciones fallidas"""
    try:
        response = requests.get('http://localhost:9001/admin/transactions/failed?limit=50', timeout=10)
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error obteniendo transacciones fallidas: {e}")
        return []

def get_pending_vavir_transactions():
    """Obtener transacciones pendientes"""
    try:
        response = requests.get('http://localhost:9001/admin/transactions/pending', timeout=10)
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error obteniendo transacciones pendientes: {e}")
        return []

def get_suspicious_vavir_transactions():
    """Obtener transacciones sospechosas"""
    try:
        response = requests.get('http://localhost:9001/admin/transactions/suspicious', timeout=10)
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error obteniendo transacciones sospechosas: {e}")
        return []

def force_vavir_health_check():
    """Forzar verificación de salud de todos los servicios VAVIR"""
    try:
        results = {}
        services = ['auth-service', 'vavir', 'vavir-gateway', 'vavir-db', 'redis']
        
        for service in services:
            result = execute_docker_command(f'docker-compose -f docker-compose.vavir.yml exec {service} echo "Health check"')
            results[service] = result
        
        return {
            'success': True,
            'services_checked': results,
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

def freeze_vavir_transaction(transaction_id, notes):
    """Congelar una transacción VAVIR"""
    try:
        response = requests.post(
            f'http://localhost:9001/admin/transactions/{transaction_id}/freeze',
            json={'notes': notes},
            timeout=30
        )
        return response.json()
    except Exception as e:
        return {'error': str(e)}

def flag_transaction_for_investigation(transaction_id, notes):
    """Marcar transacción para investigación"""
    try:
        response = requests.post(
            f'http://localhost:9001/admin/transactions/{transaction_id}/investigate',
            json={'notes': notes},
            timeout=30
        )
        return response.json()
    except Exception as e:
        return {'error': str(e)}

def emergency_rollback_transaction(transaction_id, notes):
    """Rollback de emergencia de una transacción"""
    try:
        response = requests.post(
            f'http://localhost:9001/admin/transactions/{transaction_id}/emergency-rollback',
            json={'notes': notes},
            timeout=60
        )
        return response.json()
    except Exception as e:
        return {'error': str(e)}

def get_vavir_security_events():
    """Obtener eventos de seguridad de VAVIR"""
    try:
        response = requests.get('http://localhost:9001/admin/security/events', timeout=10)
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error obteniendo eventos de seguridad: {e}")
        return []

def get_failed_auth_attempts():
    """Obtener intentos de autenticación fallidos"""
    try:
        response = requests.get('http://localhost:9002/admin/security/failed-auth', timeout=10)
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error obteniendo intentos de auth fallidos: {e}")
        return []

def detect_suspicious_patterns():
    """Detectar patrones sospechosos en VAVIR"""
    try:
        response = requests.get('http://localhost:9001/admin/security/suspicious-patterns', timeout=10)
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        logger.error(f"Error detectando patrones sospechosos: {e}")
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
            json={'notes': notes, 'force': True},
            timeout=30
        )
        return response.json()
    except Exception as e:
        return {'error': str(e)}