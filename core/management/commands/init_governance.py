from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.db import transaction

"""Inicializa cuentas y grupos de gobernanza:

Usuarios especiales (nombres exactos):
 - cocogum0000 (superusuario oculto)
 - admin0000 (superusuario visible)
 - admin000  (todos privilegios salvo cerrar/modificar cuentas críticas)
 - admin00   (edición y corrección, sin eliminar usuarios)
 - admin0    (operador: sólo crear/introducir datos, sin editar/eliminar)

Grupos creados:
 - FULL_ADMIN (para admin000)
 - EDIT_ADMIN (para admin00)
 - OPERATOR (para admin0)

Asignación de permisos (por codename wildcard):
 FULL_ADMIN: todos excepto delete user
 EDIT_ADMIN: add/change en modelos de negocio (core.Participant, api.*) sin delete en users ni participants
 OPERATOR: sólo add en modelos de negocio seleccionados (api.Producto, api.ContratoServicio, api.BilleteraVavir)

Se evita modificar contraseñas si ya existen usuarios (idempotente).
"""

BUSINESS_MODELS = [
    ('core', 'participant'),
    ('core', 'empresabase'),
    ('api', 'billeteravavir'),
    ('api', 'productos'),  # probable typo; we'll attempt to resolve dynamic
    ('api', 'producto'),
    ('api', 'contratoservicio'),
    ('api', 'profesion'),
    ('api', 'red'),
]

class Command(BaseCommand):
    help = 'Inicializa usuarios y grupos de gobernanza (idempotente)'

    def add_arguments(self, parser):
        parser.add_argument('--password', dest='password', default='ChangeMe123!', help='Password por defecto para cuentas nuevas')

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        default_password = options['password']

        # Crear superusuarios fijos
        su_hidden, _ = User.objects.get_or_create(username='cocogum0000', defaults={'is_superuser': True, 'is_staff': True})
        if not su_hidden.is_superuser:
            su_hidden.is_superuser = True; su_hidden.is_staff = True; su_hidden.save(update_fields=['is_superuser','is_staff'])
        if not su_hidden.password or su_hidden.last_login is None:
            su_hidden.set_password(default_password); su_hidden.save(update_fields=['password'])

        su_visible, _ = User.objects.get_or_create(username='admin0000', defaults={'is_superuser': True, 'is_staff': True})
        if not su_visible.is_superuser:
            su_visible.is_superuser = True; su_visible.is_staff = True; su_visible.save(update_fields=['is_superuser','is_staff'])
        if not su_visible.password or su_visible.last_login is None:
            su_visible.set_password(default_password); su_visible.save(update_fields=['password'])

        # Grupos
        full_admin, _ = Group.objects.get_or_create(name='FULL_ADMIN')
        edit_admin, _ = Group.objects.get_or_create(name='EDIT_ADMIN')
        operator, _ = Group.objects.get_or_create(name='OPERATOR')

        # Permisos globales
        all_perms = Permission.objects.select_related('content_type').all()

        # FULL_ADMIN: todos excepto delete user
        full_admin_perms = [p for p in all_perms if not (p.content_type.app_label == 'auth' and p.codename == 'delete_user')]
        full_admin.permissions.set(full_admin_perms)

        # EDIT_ADMIN: add/change en business models (excluye delete y user perms sensibles)
        edit_perms = []
        for p in all_perms:
            ct = p.content_type
            key = (ct.app_label, ct.model)
            if key in BUSINESS_MODELS and (p.codename.startswith('add_') or p.codename.startswith('change_')):
                edit_perms.append(p)
        edit_admin.permissions.set(edit_perms)

        # OPERATOR: sólo add en subset (productos, contratos, billetera)
        operator_models = {('api','producto'), ('api','contratoservicio'), ('api','billeteravavir')}
        op_perms = []
        for p in all_perms:
            ct = p.content_type
            if (ct.app_label, ct.model) in operator_models and p.codename.startswith('add_'):
                op_perms.append(p)
        operator.permissions.set(op_perms)

        # Usuarios administrativos no superuser
        admin000, _ = User.objects.get_or_create(username='admin000', defaults={'is_staff': True})
        if not admin000.password or admin000.last_login is None:
            admin000.set_password(default_password); admin000.save(update_fields=['password'])
        admin000.groups.set([full_admin])

        admin00, _ = User.objects.get_or_create(username='admin00', defaults={'is_staff': True})
        if not admin00.password or admin00.last_login is None:
            admin00.set_password(default_password); admin00.save(update_fields=['password'])
        admin00.groups.set([edit_admin])

        admin0, _ = User.objects.get_or_create(username='admin0', defaults={'is_staff': True})
        if not admin0.password or admin0.last_login is None:
            admin0.set_password(default_password); admin0.save(update_fields=['password'])
        admin0.groups.set([operator])

        self.stdout.write(self.style.SUCCESS('Gobernanza inicializada / actualizada'))