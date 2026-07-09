from typing import Any, Dict
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import AuditLog, Participant, GovernanceRole

User = get_user_model()

def audit_log(*, actor, action: str, target_model: str, target_pk: Any, metadata: Dict | None = None, ip: str | None = None):
    actor_username = actor.username if actor else 'system'
    AuditLog.objects.create(
        actor_user=actor,
        actor_username=actor_username,
        action=action,
        target_model=target_model,
        target_pk=str(target_pk),
        metadata=metadata or {},
        ip_address=ip
    )


@receiver(post_save, sender=Participant)
def participant_post_save(sender, instance: Participant, created, **kwargs):
    # System-level audit (actor none). View-level actions will have explicit actor; this is a fallback.
    audit_log(actor=None, action='CREATE' if created else 'UPDATE', target_model='Participant', target_pk=instance.pk,
              metadata={'codigo_global': instance.codigo_global})


@receiver(post_delete, sender=Participant)
def participant_post_delete(sender, instance: Participant, **kwargs):
    audit_log(actor=None, action='DELETE', target_model='Participant', target_pk=instance.pk,
              metadata={'codigo_global': instance.codigo_global})


@receiver(post_save, sender=GovernanceRole)
def governance_role_post_save(sender, instance: GovernanceRole, created, **kwargs):
    audit_log(actor=None, action='ROLE_ASSIGN' if created and instance.activo else 'UPDATE', target_model='GovernanceRole',
              target_pk=instance.pk,
              metadata={'participant': instance.participant_id, 'rol': instance.rol, 'nivel': instance.nivel, 'activo': instance.activo})

@receiver(post_delete, sender=GovernanceRole)
def governance_role_post_delete(sender, instance: GovernanceRole, **kwargs):
    audit_log(actor=None, action='ROLE_DEACTIVATE', target_model='GovernanceRole', target_pk=instance.pk,
              metadata={'participant': instance.participant_id, 'rol': instance.rol, 'nivel': instance.nivel})