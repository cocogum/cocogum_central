from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from core.models import Participant, EmpresaBase, GlobalIdSequence, GovernanceRole, AuditLog
from . import actions

class GovernanceRoleInline(admin.TabularInline):
    model = GovernanceRole
    extra = 0
    fields = ("rol", "nivel", "codigo_ambito", "activo", "creado_en")
    readonly_fields = ("creado_en",)

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
    list_display = ("codigo_global", "email", "nombre", "role", "estado_activo", "creado_en")
    search_fields = ("codigo_global", "email", "nombre")
    list_filter = ("role", "estado_activo")
    date_hierarchy = "creado_en"
    ordering = ("-creado_en",)
    inlines = [GovernanceRoleInline]
    actions = [actions.activar_participantes, actions.desactivar_participantes]

@admin.register(EmpresaBase)
class EmpresaBaseAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tipo", "slug", "activo", "creado_en")
    search_fields = ("nombre", "slug")
    list_filter = ("tipo", "activo")
    raw_id_fields = ("participante_principal",)

@admin.register(GlobalIdSequence)
class GlobalIdSequenceAdmin(admin.ModelAdmin):
    list_display = ("clave", "ultimo_valor", "actualizado_en")
    search_fields = ("clave",)

@admin.register(GovernanceRole)
class GovernanceRoleAdmin(admin.ModelAdmin):
    list_display = ("participant", "rol", "nivel", "codigo_ambito", "activo", "creado_en")
    list_filter = ("rol", "nivel", "activo")
    search_fields = ("participant__codigo_global", "participant__email", "codigo_ambito")
    raw_id_fields = ("participant",)
    actions = [actions.desactivar_roles]

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor_username", "action", "target_model", "target_pk")
    list_filter = ("action", "actor_username")
    search_fields = ("actor_username", "target_model", "target_pk")
    readonly_fields = ("created_at", "actor_user", "actor_username", "action", "target_model", "target_pk", "metadata", "ip_address")
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

User = get_user_model()
try:
    admin.site.unregister(get_user_model())
except Exception:
    pass

# Branding del sitio admin
admin.site.site_header = "Administración COCOGUM Central"
admin.site.site_title = "COCOGUM Central"
admin.site.index_title = "Panel de Control"

@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.exclude(username='cocogum0000')
