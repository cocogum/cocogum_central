"""
Middleware para registro de autenticación en audit log
"""
from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver
from core.audit import audit_log


@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    """Registrar login exitoso en audit log"""
    ip_address = get_client_ip(request)
    
    audit_log(
        actor=user,
        action='LOGIN',
        target_model='User',
        target_pk=user.pk,
        metadata={
            'username': user.username,
            'email': getattr(user, 'email', ''),
            'success': True
        },
        ip=ip_address
    )


@receiver(user_login_failed)
def log_user_login_failed(sender, credentials, request, **kwargs):
    """Registrar intento fallido de login"""
    ip_address = get_client_ip(request)
    username = credentials.get('username', 'unknown')
    
    audit_log(
        actor=None,  # No hay usuario autenticado en fallos
        action='LOGIN_FAILED',
        target_model='User',
        target_pk='unknown',
        metadata={
            'username': username,
            'success': False,
            'reason': 'invalid_credentials'
        },
        ip=ip_address
    )


def get_client_ip(request):
    """Obtener IP real del cliente considerando proxies"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


class AuthAuditMiddleware(MiddlewareMixin):
    """
    Middleware para capturar eventos de autenticación.
    Las señales user_logged_in y user_login_failed se manejan automáticamente.
    Este middleware solo asegura que la IP esté disponible en el request.
    """
    
    def process_request(self, request):
        # Guardar IP en request para uso posterior
        request.client_ip = get_client_ip(request)
        return None
