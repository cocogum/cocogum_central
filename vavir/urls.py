from django.urls import path
from .views import (
    CertifyAndForwardVavirTransactionView,
    panel_control,
    gestionar_cuentas,
    crear_cuenta,
    procesar_pago,
    monitor_transacciones,
    estado_sistema
)

app_name = 'vavir'

urlpatterns = [
    # API REST - Certificación de transacciones
    path('certify-transaction/', CertifyAndForwardVavirTransactionView.as_view(), name='certify-transaction'),
    
    # Vistas web de administración (Solo superusuarios)
    path('admin/panel/', panel_control, name='panel_control'),
    path('admin/cuentas/', gestionar_cuentas, name='gestionar_cuentas'),
    path('admin/cuentas/crear/', crear_cuenta, name='crear_cuenta'),
    path('admin/pagos/procesar/', procesar_pago, name='procesar_pago'),
    path('admin/monitor/', monitor_transacciones, name='monitor_transacciones'),
    path('admin/estado/', estado_sistema, name='estado_sistema'),
]


