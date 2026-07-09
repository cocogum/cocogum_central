from django.urls import path
from .views import (
    BilleteraDetailView,
    ConsultarBilleteraVavir,
    SolicitarModificacionBilletera,
    InternalParticipantCreateView,
    GovernanceRoleListCreateView,
    GovernanceRoleDeactivateView,
    ProfileView,
    PasswordChangeView,
    InternalPingView,
    VavirAccountCreateView,
    VavirCreditView,
    VavirDiscountView,
    VavirHealthView,
    NotificarPagoPortalView,  # M2M endpoint
)
# from .validation_views import (
#     validate_emprodem_transaction,
#     validate_red_transaction,
#     get_transaction_validation_status,
#     get_pending_validations,
#     get_blocked_transactions,
#     resolve_discrepancy,
# )


urlpatterns = [
    path('billeteras/<str:usuario_id>/', BilleteraDetailView.as_view(), name='billetera-detail'),
    path('vavir/consultar/<str:usuario_id>/', ConsultarBilleteraVavir.as_view(), name='consultar-billetera-vavir'),
    path('vavir/modificar/', SolicitarModificacionBilletera.as_view(), name='modificar-billetera-vavir'),
    path('internal/participants/', InternalParticipantCreateView.as_view(), name='internal-participant-create'),
    path('internal/governance/roles/', GovernanceRoleListCreateView.as_view(), name='governance-roles'),
    path('internal/governance/roles/<int:role_id>/deactivate/', GovernanceRoleDeactivateView.as_view(), name='governance-role-deactivate'),
    path('internal/ping/', InternalPingView.as_view(), name='internal-ping'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('profile/change-password/', PasswordChangeView.as_view(), name='profile-change-password'),
    
    # VAVIR Integration endpoints (internal only)
    path('internal/vavir/accounts/', VavirAccountCreateView.as_view(), name='vavir-account-create'),
    path('internal/vavir/credit/', VavirCreditView.as_view(), name='vavir-credit'),
    path('internal/vavir/discount/', VavirDiscountView.as_view(), name='vavir-discount'),
    path('internal/vavir/health/', VavirHealthView.as_view(), name='vavir-health'),
    
    # M2M endpoint for Portales → COCOGUM → VAVIR flow
    path('m2m/notificar-pago/', NotificarPagoPortalView.as_view(), name='m2m-notificar-pago'),
    
    # # Cross-Validation System endpoints (DISABLED - pending implementation)
    # path('internal/validation/emprodem/', validate_emprodem_transaction, name='validate-emprodem'),
    # path('internal/validation/red/', validate_red_transaction, name='validate-red'),
    # path('internal/validation/status/<str:transaction_id>/', get_transaction_validation_status, name='validation-status'),
    # path('internal/validation/pending/', get_pending_validations, name='pending-validations'),
    # path('internal/validation/blocked/', get_blocked_transactions, name='blocked-transactions'),
    # path('internal/validation/resolve/<str:transaction_id>/', resolve_discrepancy, name='resolve-discrepancy'),
]