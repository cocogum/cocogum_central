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
)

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
]