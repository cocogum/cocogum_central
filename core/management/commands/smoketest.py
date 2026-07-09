import os
import json
import uuid
import requests
from django.core.management.base import BaseCommand
from django.conf import settings
from core.models import AuditLog, GovernanceRole, Participant

class Command(BaseCommand):
    help = "Realiza un smoke test end-to-end sobre endpoints internos y secuencia."

    def add_arguments(self, parser):
        parser.add_argument('--host', default='http://localhost:8000', help='Base URL del servicio (default http://localhost:8000)')
        parser.add_argument('--email', default=None, help='Email a usar (por defecto genera uno aleatorio)')

    def handle(self, *args, **options):
        base = options['host'].rstrip('/')
        token = getattr(settings, 'INTERNAL_SHARED_TOKEN', None)
        if not token:
            self.stderr.write(self.style.ERROR('INTERNAL_SHARED_TOKEN no configurado.'))
            return 1
        email = options['email'] or f"smoke_{uuid.uuid4().hex[:8]}@example.com"
        nombre = 'Smoke Test'
        pais = 'CO'

        def _req(method, path, **kw):
            url = f"{base}{path}"
            headers = kw.pop('headers', {})
            headers['X-Internal-Auth'] = token
            r = requests.request(method, url, headers=headers, timeout=10, **kw)
            return r

        self.stdout.write(self.style.NOTICE(f"[1] Creando/actualizando participant {email}"))
        r = _req('post', '/api/internal/participants/', json={'email': email, 'nombre': nombre, 'pais': pais})
        if r.status_code != 200:
            self.stderr.write(self.style.ERROR(f"Fallo participant: {r.status_code} {r.text}"))
            return 1
        participant_data = r.json()
        participant_id = participant_data.get('id')
        self.stdout.write(self.style.SUCCESS(f"Participant OK id={participant_id} codigo={participant_data.get('codigo_global')}"))

        self.stdout.write(self.style.NOTICE("[2] Listando roles gobernanza (esperado lista)"))
        r = _req('get', '/api/internal/governance/roles/')
        if r.status_code != 200:
            self.stderr.write(self.style.ERROR(f"Fallo listar roles: {r.status_code} {r.text}"))
            return 1
        roles_iniciales = r.json()
        self.stdout.write(self.style.SUCCESS(f"Roles iniciales={len(roles_iniciales)}"))

        self.stdout.write(self.style.NOTICE("[3] Creando rol governance GLOBAL ADMIN"))
        r = _req('post', '/api/internal/governance/roles/', json={'participant': participant_id, 'nivel': 'GLOBAL', 'rol': 'ADMIN'})
        if r.status_code not in (200, 201):
            self.stderr.write(self.style.ERROR(f"Fallo crear rol: {r.status_code} {r.text}"))
            return 1
        role_id = r.json().get('id')
        self.stdout.write(self.style.SUCCESS(f"Rol creado id={role_id}"))

        self.stdout.write(self.style.NOTICE("[4] Desactivando rol"))
        r = _req('post', f'/api/internal/governance/roles/{role_id}/deactivate/')
        if r.status_code != 200:
            self.stderr.write(self.style.ERROR(f"Fallo desactivar rol: {r.status_code} {r.text}"))
            return 1
        self.stdout.write(self.style.SUCCESS("Rol desactivado"))

        self.stdout.write(self.style.NOTICE("[5] Resumen auditoría recientes"))
        logs = list(AuditLog.objects.order_by('-id')[:10].values('id','action','target_model','target_pk','actor_username'))
        self.stdout.write(json.dumps(logs, indent=2, ensure_ascii=False))

        self.stdout.write(self.style.SUCCESS("Smoke test completado correctamente."))
        return 0
