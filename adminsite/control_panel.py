"""
Panel de Control Administrativo para COCOGUM Central
Incluye: Autenticación, Respaldos, Detección de Fraude
"""
from django.contrib import admin
from django.urls import path, reverse
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils.html import format_html
from django.db.models import Count, Sum, Q, F
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
import asyncio
import json

from core.models import Participant, AuditLog
from core.vavir_client import vavir_client


class ControlPanelAdmin(admin.ModelAdmin):
    """Panel de Control Principal para Administración"""
    
    change_list_template = 'admin/control_panel.html'
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False
    
    def changelist_view(self, request, extra_context=None):
        """Vista principal del panel de control"""
        
        # Estadísticas de participantes
        total_participantes = Participant.objects.count()
        participantes_activos = Participant.objects.filter(estado_activo=True).count()
        participantes_vavir = Participant.objects.exclude(numero_afiliado__isnull=True).count()
        
        # Estadísticas por rol
        stats_roles = Participant.objects.values('role').annotate(
            total=Count('id')
        ).order_by('-total')
        
        # Auditoría reciente
        recent_audits = AuditLog.objects.select_related(
            'actor_user'
        ).order_by('-created_at')[:20]
        
        # Transacciones sospechosas (últimas 24h)
        yesterday = timezone.now() - timedelta(days=1)
        suspicious_activity = self._detect_suspicious_activity(yesterday)
        
        # Health check VAVIR
        vavir_status = self._check_vavir_health()
        
        # Estadísticas de autenticación (últimas 24h)
        auth_stats = self._get_auth_stats(yesterday)
        
        context = {
            **self.admin_site.each_context(request),
            'title': 'Panel de Control - COCOGUM Central',
            'total_participantes': total_participantes,
            'participantes_activos': participantes_activos,
            'participantes_vavir': participantes_vavir,
            'stats_roles': stats_roles,
            'recent_audits': recent_audits,
            'suspicious_activity': suspicious_activity,
            'vavir_status': vavir_status,
            'auth_stats': auth_stats,
            'opts': self.model._meta,
        }
        
        return render(request, self.change_list_template, context)
    
    def _detect_suspicious_activity(self, since):
        """Detectar actividad sospechosa en logs de auditoría"""
        suspicious = []
        
        # 1. Múltiples intentos de acceso fallidos
        failed_attempts = AuditLog.objects.filter(
            created_at__gte=since,
            action='LOGIN_FAILED'
        ).values('ip_address').annotate(
            attempts=Count('id')
        ).filter(attempts__gte=5)
        
        for item in failed_attempts:
            suspicious.append({
                'tipo': 'MULTIPLE_LOGIN_FAILURES',
                'severidad': 'ALTA',
                'ip': item['ip_address'],
                'intentos': item['attempts'],
                'descripcion': f"IP {item['ip_address']} con {item['attempts']} intentos fallidos de login"
            })
        
        # 2. Cambios masivos de roles en corto tiempo
        role_changes = AuditLog.objects.filter(
            created_at__gte=since,
            action='ROLE_ASSIGN'
        ).values('actor_username').annotate(
            changes=Count('id')
        ).filter(changes__gte=10)
        
        for item in role_changes:
            suspicious.append({
                'tipo': 'MASS_ROLE_CHANGES',
                'severidad': 'MEDIA',
                'usuario': item['actor_username'],
                'cambios': item['changes'],
                'descripcion': f"Usuario {item['actor_username']} realizó {item['changes']} cambios de rol"
            })
        
        # 3. Creación masiva de participantes
        mass_creation = AuditLog.objects.filter(
            created_at__gte=since,
            action='CREATE',
            target_model='Participant'
        ).values('actor_username').annotate(
            creations=Count('id')
        ).filter(creations__gte=20)
        
        for item in mass_creation:
            suspicious.append({
                'tipo': 'MASS_PARTICIPANT_CREATION',
                'severidad': 'MEDIA',
                'usuario': item['actor_username'],
                'creaciones': item['creations'],
                'descripcion': f"Usuario {item['actor_username']} creó {item['creations']} participantes"
            })
        
        # 4. Acceso desde múltiples IPs en corto tiempo
        multi_ip_access = AuditLog.objects.filter(
            created_at__gte=since
        ).values('actor_username').annotate(
            unique_ips=Count('ip_address', distinct=True)
        ).filter(unique_ips__gte=5)
        
        for item in multi_ip_access:
            suspicious.append({
                'tipo': 'MULTI_IP_ACCESS',
                'severidad': 'ALTA',
                'usuario': item['actor_username'],
                'ips': item['unique_ips'],
                'descripcion': f"Usuario {item['actor_username']} accedió desde {item['unique_ips']} IPs diferentes"
            })
        
        return suspicious
    
    def _check_vavir_health(self):
        """Verificar estado del servicio VAVIR"""
        try:
            result = asyncio.run(vavir_client.health_check())
            return {
                'status': result.get('status', 'unknown'),
                'online': result.get('status') == 'healthy',
                'version': result.get('version', 'N/A'),
                'service': result.get('service', 'N/A')
            }
        except Exception as e:
            return {
                'status': 'error',
                'online': False,
                'error': str(e)
            }
    
    def _get_auth_stats(self, since):
        """Obtener estadísticas de autenticación"""
        total_logins = AuditLog.objects.filter(
            created_at__gte=since,
            action='LOGIN'
        ).count()
        
        failed_logins = AuditLog.objects.filter(
            created_at__gte=since,
            action='LOGIN_FAILED'
        ).count()
        
        unique_users = AuditLog.objects.filter(
            created_at__gte=since,
            action='LOGIN'
        ).values('actor_username').distinct().count()
        
        return {
            'total_logins': total_logins,
            'failed_logins': failed_logins,
            'unique_users': unique_users,
            'success_rate': (total_logins / (total_logins + failed_logins) * 100) if (total_logins + failed_logins) > 0 else 0
        }
    
    def get_urls(self):
        """URLs personalizadas del panel"""
        urls = super().get_urls()
        custom_urls = [
            path('backup/', self.admin_site.admin_view(self.backup_view), name='backup'),
            path('vavir-transactions/', self.admin_site.admin_view(self.vavir_transactions_view), name='vavir_transactions'),
            path('fraud-detection/', self.admin_site.admin_view(self.fraud_detection_view), name='fraud_detection'),
            path('block-user/<int:user_id>/', self.admin_site.admin_view(self.block_user_view), name='block_user'),
        ]
        return custom_urls + urls
    
    def backup_view(self, request):
        """Vista para gestión de respaldos"""
        from django.core.management import call_command
        from io import StringIO
        import subprocess
        
        if request.method == 'POST':
            backup_type = request.POST.get('backup_type')
            
            if backup_type == 'database':
                try:
                    # Backup de PostgreSQL
                    from django.conf import settings
                    db_config = settings.DATABASES['default']
                    
                    timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
                    backup_file = f"/tmp/cocogum_backup_{timestamp}.sql"
                    
                    cmd = [
                        'pg_dump',
                        '-h', db_config.get('HOST', 'localhost'),
                        '-U', db_config.get('USER'),
                        '-d', db_config.get('NAME'),
                        '-f', backup_file
                    ]
                    
                    result = subprocess.run(cmd, capture_output=True, text=True)
                    
                    if result.returncode == 0:
                        messages.success(request, f"Backup de base de datos creado: {backup_file}")
                    else:
                        messages.error(request, f"Error creando backup: {result.stderr}")
                        
                except Exception as e:
                    messages.error(request, f"Error: {e}")
            
            elif backup_type == 'auditlog':
                try:
                    # Exportar audit logs a JSON
                    timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
                    backup_file = f"/tmp/auditlog_backup_{timestamp}.json"
                    
                    logs = AuditLog.objects.all().values(
                        'created_at', 'actor_username', 'action', 
                        'target_model', 'target_pk', 'metadata', 'ip_address'
                    )
                    
                    with open(backup_file, 'w') as f:
                        json.dump(list(logs), f, default=str, indent=2)
                    
                    messages.success(request, f"Backup de audit logs creado: {backup_file}")
                    
                except Exception as e:
                    messages.error(request, f"Error: {e}")
            
            return redirect('admin:backup')
        
        # Listar backups existentes
        import os
        backups = []
        try:
            for file in os.listdir('/tmp'):
                if file.startswith('cocogum_backup_') or file.startswith('auditlog_backup_'):
                    filepath = os.path.join('/tmp', file)
                    backups.append({
                        'nombre': file,
                        'tamano': os.path.getsize(filepath),
                        'fecha': timezone.datetime.fromtimestamp(os.path.getmtime(filepath))
                    })
        except Exception:
            pass
        
        context = {
            **self.admin_site.each_context(request),
            'title': 'Gestión de Respaldos',
            'backups': backups,
            'opts': self.model._meta,
        }
        
        return render(request, 'admin/backup.html', context)
    
    def vavir_transactions_view(self, request):
        """Vista de transacciones VAVIR con detección de fraude"""
        
        # Filtros
        days = int(request.GET.get('days', 7))
        min_amount = Decimal(request.GET.get('min_amount', '0'))
        since = timezone.now() - timedelta(days=days)
        
        # Obtener transacciones de audit log
        transactions = AuditLog.objects.filter(
            created_at__gte=since,
            action='VAVIR_CREDIT'
        ).order_by('-created_at')
        
        # Análisis de patrones sospechosos
        suspicious_patterns = []
        
        # Patrón 1: Transacciones de mismo monto repetidas
        from collections import Counter
        amounts = [float(t.metadata.get('monto_cop', 0)) for t in transactions if t.metadata]
        amount_counts = Counter(amounts)
        
        for amount, count in amount_counts.items():
            if count >= 5 and amount > 0:
                suspicious_patterns.append({
                    'tipo': 'MONTO_REPETIDO',
                    'severidad': 'MEDIA',
                    'monto': amount,
                    'repeticiones': count,
                    'descripcion': f"Monto ₡{amount:,.0f} se repite {count} veces"
                })
        
        # Patrón 2: Transacciones a misma hora exacta
        time_pattern = {}
        for t in transactions:
            time_key = t.created_at.strftime('%H:%M')
            time_pattern[time_key] = time_pattern.get(time_key, 0) + 1
        
        for time_key, count in time_pattern.items():
            if count >= 10:
                suspicious_patterns.append({
                    'tipo': 'HORA_EXACTA',
                    'severidad': 'ALTA',
                    'hora': time_key,
                    'transacciones': count,
                    'descripcion': f"{count} transacciones a las {time_key} exactas"
                })
        
        # Patrón 3: Vendedor con múltiples transacciones en minutos
        vendor_times = {}
        for t in transactions:
            if t.metadata and 'vendedor' in t.metadata:
                vendor = t.metadata['vendedor']
                if vendor not in vendor_times:
                    vendor_times[vendor] = []
                vendor_times[vendor].append(t.created_at)
        
        for vendor, times in vendor_times.items():
            times.sort()
            rapid_count = 0
            for i in range(1, len(times)):
                if (times[i] - times[i-1]).total_seconds() < 60:
                    rapid_count += 1
            
            if rapid_count >= 5:
                suspicious_patterns.append({
                    'tipo': 'VENDEDOR_RAPIDO',
                    'severidad': 'ALTA',
                    'vendedor': vendor,
                    'transacciones_rapidas': rapid_count,
                    'descripcion': f"Vendedor {vendor} con {rapid_count} transacciones en <1 minuto"
                })
        
        context = {
            **self.admin_site.each_context(request),
            'title': 'Transacciones VAVIR - Detección de Fraude',
            'transactions': transactions[:100],  # Limitar a 100
            'total_transactions': transactions.count(),
            'suspicious_patterns': suspicious_patterns,
            'days': days,
            'min_amount': min_amount,
            'opts': self.model._meta,
        }
        
        return render(request, 'admin/vavir_transactions.html', context)
    
    def fraud_detection_view(self, request):
        """Vista dedicada a detección de fraude"""
        
        # Análisis de los últimos 30 días
        since = timezone.now() - timedelta(days=30)
        
        # 1. Usuarios con actividad anormal
        abnormal_users = []
        
        user_activity = AuditLog.objects.filter(
            created_at__gte=since
        ).values('actor_username').annotate(
            total_actions=Count('id'),
            unique_days=Count('created_at__date', distinct=True),
            unique_ips=Count('ip_address', distinct=True)
        )
        
        for activity in user_activity:
            score = 0
            reasons = []
            
            # Alto número de acciones
            if activity['total_actions'] > 1000:
                score += 3
                reasons.append(f"{activity['total_actions']} acciones totales")
            
            # Múltiples IPs
            if activity['unique_ips'] > 10:
                score += 2
                reasons.append(f"{activity['unique_ips']} IPs diferentes")
            
            # Actividad muy distribuida o muy concentrada
            avg_per_day = activity['total_actions'] / max(activity['unique_days'], 1)
            if avg_per_day > 100:
                score += 2
                reasons.append(f"{avg_per_day:.0f} acciones/día promedio")
            
            if score >= 5:
                abnormal_users.append({
                    'username': activity['actor_username'],
                    'score': score,
                    'reasons': ', '.join(reasons),
                    'actions': activity['total_actions']
                })
        
        # 2. IPs bloqueadas/sospechosas
        suspicious_ips = AuditLog.objects.filter(
            created_at__gte=since,
            action='LOGIN_FAILED'
        ).values('ip_address').annotate(
            failures=Count('id')
        ).filter(failures__gte=10).order_by('-failures')
        
        # 3. Horarios inusuales (madrugada)
        night_activity = AuditLog.objects.filter(
            created_at__gte=since,
            created_at__hour__gte=2,
            created_at__hour__lt=5
        ).values('actor_username').annotate(
            night_actions=Count('id')
        ).filter(night_actions__gte=50)
        
        context = {
            **self.admin_site.each_context(request),
            'title': 'Sistema de Detección de Fraude',
            'abnormal_users': abnormal_users,
            'suspicious_ips': suspicious_ips,
            'night_activity': night_activity,
            'opts': self.model._meta,
        }
        
        return render(request, 'admin/fraud_detection.html', context)
    
    def block_user_view(self, request, user_id):
        """Bloquear usuario sospechoso"""
        try:
            participant = Participant.objects.get(id=user_id)
            participant.estado_activo = False
            participant.save()
            
            # Registrar en audit log
            from core.audit import audit_log
            audit_log(
                actor=request.user,
                action='BLOCK_USER',
                target_model='Participant',
                target_pk=user_id,
                metadata={'reason': 'suspicious_activity'}
            )
            
            messages.success(request, f"Usuario {participant.email} bloqueado exitosamente")
        except Participant.DoesNotExist:
            messages.error(request, "Usuario no encontrado")
        
        return redirect(request.META.get('HTTP_REFERER', 'admin:index'))


# Modelo dummy para registrar en el admin
class ControlPanel(Participant):
    class Meta:
        proxy = True
        app_label = 'core'
        verbose_name = 'Panel de Control'
        verbose_name_plural = 'Panel de Control'


admin.site.register(ControlPanel, ControlPanelAdmin)
