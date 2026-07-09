from django.contrib import messages
from django.db import transaction
from core.audit import audit_log

# Reusable admin actions.

def activar_participantes(modeladmin, request, queryset):
    desactivados = queryset.filter(estado_activo=False)
    count = desactivados.count()
    if count == 0:
        modeladmin.message_user(request, "No había participantes desactivados.", level=messages.INFO)
        return
    with transaction.atomic():
        for obj in desactivados:
            obj.estado_activo = True
            obj.save(update_fields=["estado_activo", "actualizado_en"])
            audit_log(actor=request.user, action='UPDATE', target_model='Participant', target_pk=obj.pk,
                      metadata={'field': 'estado_activo', 'new': True})
    modeladmin.message_user(request, f"{count} participante(s) activado(s).", level=messages.SUCCESS)


def desactivar_participantes(modeladmin, request, queryset):
    activos = queryset.filter(estado_activo=True)
    count = activos.count()
    if count == 0:
        modeladmin.message_user(request, "No había participantes activos.", level=messages.INFO)
        return
    with transaction.atomic():
        for obj in activos:
            obj.estado_activo = False
            obj.save(update_fields=["estado_activo", "actualizado_en"])
            audit_log(actor=request.user, action='UPDATE', target_model='Participant', target_pk=obj.pk,
                      metadata={'field': 'estado_activo', 'new': False})
    modeladmin.message_user(request, f"{count} participante(s) desactivado(s).", level=messages.WARNING)


def desactivar_roles(modeladmin, request, queryset):
    activos = queryset.filter(activo=True)
    count = activos.count()
    if count == 0:
        modeladmin.message_user(request, "No había roles activos.", level=messages.INFO)
        return
    with transaction.atomic():
        for obj in activos:
            obj.activo = False
            obj.save(update_fields=["activo", "actualizado_en"])
            audit_log(actor=request.user, action='ROLE_DEACTIVATE', target_model='GovernanceRole', target_pk=obj.pk,
                      metadata={'participant': obj.participant_id, 'rol': obj.rol, 'nivel': obj.nivel, 'codigo_ambito': obj.codigo_ambito})
    modeladmin.message_user(request, f"{count} rol(es) desactivado(s).", level=messages.WARNING)


activar_participantes.short_description = "Activar participantes seleccionados"
desactivar_participantes.short_description = "Desactivar participantes seleccionados"
desactivar_roles.short_description = "Desactivar roles seleccionados"
