from django.urls import path
from . import views

app_name = 'cdocogum'

urlpatterns = [
    # Panel principal
    path('', views.cdocogum_dashboard, name='dashboard'),
    
    # Autenticación
    path('logout/', views.cdocogum_logout, name='logout'),
    
    # Monitoreo del sistema
    path('api/system-status/', views.cdocogum_system_status, name='system_status'),
    
    # Acciones de emergencia
    path('api/emergency-action/', views.cdocogum_emergency_action, name='emergency_action'),
    
    # Monitor de transacciones
    path('transactions/', views.cdocogum_transaction_monitor, name='transaction_monitor'),
    
    # Intervención manual
    path('api/manual-intervention/', views.cdocogum_manual_intervention, name='manual_intervention'),
    
    # Monitor de seguridad
    path('security/', views.cdocogum_security_monitor, name='security_monitor'),
]