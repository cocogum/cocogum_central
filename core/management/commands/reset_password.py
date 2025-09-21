from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model

class Command(BaseCommand):
    help = "Resetea (forza) la contraseña de un usuario Django sin condiciones (aunque ya haya iniciado sesión)."

    def add_arguments(self, parser):
        parser.add_argument('--username', required=True, help='Nombre de usuario a resetear')
        parser.add_argument('--password', required=True, help='Nueva contraseña a establecer')
        parser.add_argument('--no-create', dest='no_create', action='store_true', help='Fallar si el usuario no existe en vez de crearlo')

    def handle(self, *args, **options):
        username = options['username']
        new_password = options['password']
        no_create = options['no_create']
        User = get_user_model()

        try:
            user = User.objects.get(username=username)
            created = False
        except User.DoesNotExist:
            if no_create:
                raise CommandError(f"Usuario '{username}' no existe (usa sin --no-create para crearlo).")
            user = User(username=username, is_staff=True)
            # Por defecto no superuser salvo que sea uno de los designados
            if username in {'cocogum0000','admin0000'}:
                user.is_superuser = True
            user.save()
            created = True

        user.set_password(new_password)
        user.save(update_fields=['password'])

        action = 'creado y password asignada' if created else 'password actualizada'
        self.stdout.write(self.style.SUCCESS(f"Usuario '{username}' {action}."))
        return 0
