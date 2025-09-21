import uuid
from django.db import models, transaction
from django.utils import timezone
from django.contrib.auth import get_user_model

User = get_user_model()

class Participant(models.Model):
    """Representa a una persona participante en el ecosistema COCOGUM.

    Campos nuevos para soportar gobernanza y flujo de registro:
    - email / nombre / pais: usados por el microservicio de registro.
    - codigo_global: se autogenera si queda vacío usando GlobalIdSequence.
    """
    class Role(models.TextChoices):
        INVITADO = 'INV', 'Invitado'
        AFILIADO = 'AFI', 'Afiliado'
        ASOCIADO = 'ASO', 'Asociado'
        SOCIO = 'SOC', 'Socio'

    id = models.BigAutoField(primary_key=True)
    codigo_global = models.CharField(max_length=50, unique=True, help_text="COCOGUM ID (temporal o definitivo)", blank=True)
    email = models.EmailField(max_length=255, unique=True, null=True, blank=True)
    nombre = models.CharField(max_length=255, null=True, blank=True)
    pais = models.CharField(max_length=3, null=True, blank=True, help_text="ISO-3166 ALPHA-2 o ALPHA-3")
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='participant')
    role = models.CharField(max_length=3, choices=Role.choices, default=Role.INVITADO)
    estado_activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(default=timezone.now)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['codigo_global']),
            models.Index(fields=['role']),
            models.Index(fields=['email']),
        ]
        verbose_name = 'Participante'
        verbose_name_plural = 'Participantes'

    def save(self, *args, **kwargs):
        # Autogenerar codigo_global si está vacío (protegido contra condiciones de carrera)
        if not self.codigo_global:
            with transaction.atomic():
                try:
                    # Bloquea fila existente si ya fue creada por otro worker
                    seq = GlobalIdSequence.objects.select_for_update().get(clave='GLOBAL')
                except GlobalIdSequence.DoesNotExist:
                    # Crear secuencia inicial de forma segura dentro de la transacción
                    seq = GlobalIdSequence.objects.create(clave='GLOBAL', ultimo_valor=0)
                next_val = seq.siguiente()
                self.codigo_global = f"CG-{next_val:08d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.codigo_global} ({self.get_role_display()})"

class EmpresaBase(models.Model):
    class Tipo(models.TextChoices):
        EMIL = 'EMIL', 'Empresa de Impacto Local'
        EMPRODEM = 'EMPRODEM', 'Empresa de Producción y Desarrollo Municipal'
        EMPRODEDE = 'EMPRODEDE', 'Empresa de Producción y Desarrollo Departamental'
        EMPRODER = 'EMPRODER', 'Empresa de Producción y Desarrollo Regional'

    id = models.BigAutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    nombre = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    participante_principal = models.ForeignKey(Participant, on_delete=models.PROTECT, related_name='empresas_principales')
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(default=timezone.now)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['tipo']),
            models.Index(fields=['slug']),
        ]
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'

    def __str__(self):
        return f"{self.nombre} ({self.tipo})"

class GlobalIdSequence(models.Model):
    """Secuencia para generación de COCOGUM ID.
    Futuro: podría particionarse por país o tipo.
    """
    clave = models.CharField(max_length=20, unique=True)
    ultimo_valor = models.PositiveBigIntegerField(default=0)
    actualizado_en = models.DateTimeField(auto_now=True)

    def siguiente(self) -> int:
        """Incrementa y devuelve el siguiente valor de la secuencia.
        Nota: usamos save() sin update_fields erróneo para asegurar actualización del timestamp.
        """
        self.ultimo_valor += 1
        # Guardar (actualiza 'actualizado_en')
        self.save(update_fields=['ultimo_valor', 'actualizado_en'])
        return self.ultimo_valor

    def __str__(self):
        return f"{self.clave}:{self.ultimo_valor}"


class GovernanceRole(models.Model):
    """Rol de gobernanza asignado a un Participant sobre un ámbito jerárquico.
    Nivel + codigo_ambito determinan el alcance. Para GLOBAL no se requiere codigo_ambito.
    """
    class Nivel(models.TextChoices):
        GLOBAL = 'GLOBAL', 'Global'
        REGION = 'REGION', 'Regional'
        DEPARTAMENTO = 'DEPARTAMENTO', 'Departamental'
        MUNICIPIO = 'MUNICIPIO', 'Municipal'

    class Rol(models.TextChoices):
        ADMIN = 'ADMIN', 'Administrador'
        MODERADOR = 'MOD', 'Moderador'
        REVISOR = 'REV', 'Revisor'
        OPERADOR = 'OP', 'Operador'

    id = models.BigAutoField(primary_key=True)
    participant = models.ForeignKey(Participant, on_delete=models.CASCADE, related_name='governance_roles')
    nivel = models.CharField(max_length=15, choices=Nivel.choices)
    rol = models.CharField(max_length=8, choices=Rol.choices)
    codigo_ambito = models.CharField(max_length=50, blank=True, null=True, help_text="Código región/departamento/municipio según catálogo geo")
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(default=timezone.now)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['nivel']),
            models.Index(fields=['rol']),
            models.Index(fields=['codigo_ambito']),
        ]
        constraints = [
            models.UniqueConstraint(fields=['participant', 'nivel', 'codigo_ambito', 'rol'], name='uniq_role_scope_participant')
        ]
        verbose_name = 'Rol de Gobernanza'
        verbose_name_plural = 'Roles de Gobernanza'

    def __str__(self):
        scope = self.codigo_ambito or 'GLOBAL'
        return f"{self.participant.codigo_global} {self.rol} @ {self.nivel}:{scope}"


class AuditLog(models.Model):
    """Registro inmutable de acciones administrativas y del sistema.
    actor_user: usuario Django (si existe sesión)
    actor_username: redundancia para conservar autoría incluso si usuario se elimina
    target_model / target_pk: objeto afectado
    action: tipo de acción
    metadata: JSON con detalles (cambios, campos, valores previos)
    """
    class Action(models.TextChoices):
        CREATE = 'CREATE', 'Creación'
        UPDATE = 'UPDATE', 'Actualización'
        DELETE = 'DELETE', 'Eliminación'
        ROLE_ASSIGN = 'ROLE_ASSIGN', 'Asignación Rol'
        ROLE_DEACTIVATE = 'ROLE_DEACTIVATE', 'Desactivación Rol'
        LOGIN = 'LOGIN', 'Login'
        OTHER = 'OTHER', 'Otro'

    id = models.BigAutoField(primary_key=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    actor_user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='audit_logs')
    actor_username = models.CharField(max_length=150, db_index=True)
    action = models.CharField(max_length=20, choices=Action.choices, db_index=True)
    target_model = models.CharField(max_length=100, db_index=True)
    target_pk = models.CharField(max_length=100, db_index=True)
    metadata = models.JSONField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['actor_username', 'action']),
            models.Index(fields=['target_model', 'target_pk']),
        ]
        verbose_name = 'Log Auditoría'
        verbose_name_plural = 'Logs Auditoría'

    def __str__(self):
        return f"{self.created_at.isoformat()} {self.actor_username} {self.action} {self.target_model}:{self.target_pk}"
