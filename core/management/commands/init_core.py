from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import GlobalIdSequence


class Command(BaseCommand):
    help = "Ensure initial GlobalIdSequence row exists (id=1)."

    def handle(self, *args, **options):
        with transaction.atomic():
            obj, created = GlobalIdSequence.objects.select_for_update().get_or_create(
                id=1,
                defaults={"ultimo_valor": 0},
            )
            if created:
                self.stdout.write(self.style.SUCCESS("GlobalIdSequence initialized (ultimo_valor=0)"))
            else:
                self.stdout.write(self.style.WARNING("GlobalIdSequence already exists (ultimo_valor=%s)" % obj.ultimo_valor))
        self.stdout.write(self.style.SUCCESS("init_core completed."))
