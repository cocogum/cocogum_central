import uuid
from django.db import models, transaction
from django.utils import timezone
from django.contrib.auth import get_user_model

User = get_user_model()

class Participant(models.Model):
    """Representa a una persona participante en el ecosistema COCOGUM.

    Sistema de identificación única: CEP + CÓDIGO_EMIL + CONSECUTIVO_EMIL
    Ejemplo: 12345-67890-123 (CEP-EMIL-CONSECUTIVO)
    
    Solo AFILIADOS, ASOCIADOS y SOCIOS pueden realizar transacciones VAVIR.
    Los PRODUCTORES deben pertenecer a la organización con rol combinado.
    """
    class Role(models.TextChoices):
        INVITADO = 'INV', 'Invitado'
        AFILIADO = 'AFI', 'Afiliado'
        ASOCIADO = 'ASO', 'Asociado'
        SOCIO = 'SOC', 'Socio'
        AFILIADO_PRODUCTOR = 'AFI_PROD', 'Afiliado-Productor'
        ASOCIADO_PRODUCTOR = 'ASO_PROD', 'Asociado-Productor'
        SOCIO_PRODUCTOR = 'SOC_PROD', 'Socio-Productor'

    id = models.BigAutoField(primary_key=True)
    codigo_global = models.CharField(max_length=50, unique=True, help_text="COCOGUM ID (temporal o definitivo)", blank=True)
    
    # Sistema de identificación única para transacciones VAVIR
    numero_afiliado = models.CharField(max_length=20, unique=True, null=True, blank=True, 
                                      help_text="Formato: CEP-CODIGO_EMIL-CONSECUTIVO (ej: 12345-67890-123)")
    codigo_cep = models.CharField(max_length=10, null=True, blank=True, help_text="Código CEP del municipio")
    codigo_emil = models.CharField(max_length=10, null=True, blank=True, help_text="Código COCOGUM de la EMIL")
    consecutivo_emil = models.CharField(max_length=10, null=True, blank=True, help_text="Consecutivo asignado por EMIL")
    
    email = models.EmailField(max_length=255, unique=True, null=True, blank=True)
    nombre = models.CharField(max_length=255, null=True, blank=True)
    pais = models.CharField(max_length=3, null=True, blank=True, help_text="ISO-3166 ALPHA-2 o ALPHA-3")
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='participant')
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.INVITADO)
    estado_activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(default=timezone.now)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['codigo_global']),
            models.Index(fields=['role']),
            models.Index(fields=['email']),
            models.Index(fields=['numero_afiliado']),
            models.Index(fields=['codigo_cep']),
            models.Index(fields=['codigo_emil']),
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
        
        # Generar numero_afiliado si tiene los componentes
        if self.codigo_cep and self.codigo_emil and self.consecutivo_emil and not self.numero_afiliado:
            self.numero_afiliado = f"{self.codigo_cep}-{self.codigo_emil}-{self.consecutivo_emil}"
            
        super().save(*args, **kwargs)

    def can_make_vavir_transactions(self):
        """Solo AFILIADOS, ASOCIADOS y SOCIOS pueden realizar transacciones VAVIR"""
        transaction_roles = [
            self.Role.AFILIADO, self.Role.ASOCIADO, self.Role.SOCIO,
            self.Role.AFILIADO_PRODUCTOR, self.Role.ASOCIADO_PRODUCTOR, self.Role.SOCIO_PRODUCTOR
        ]
        return self.role in transaction_roles and self.numero_afiliado and self.estado_activo

    def is_producer(self):
        """Verifica si es un productor (productos o servicios)"""
        producer_roles = [
            self.Role.AFILIADO_PRODUCTOR, self.Role.ASOCIADO_PRODUCTOR, self.Role.SOCIO_PRODUCTOR
        ]
        return self.role in producer_roles

    def extract_cep_from_numero_afiliado(self):
        """Extrae el código CEP del número de afiliado"""
        if self.numero_afiliado:
            return self.numero_afiliado.split('-')[0]
        return self.codigo_cep

    def validate_numero_afiliado_format(self):
        """Valida que el formato del número de afiliado sea correcto"""
        if not self.numero_afiliado:
            return False
        parts = self.numero_afiliado.split('-')
        return len(parts) == 3 and all(part.isdigit() for part in parts)

    def __str__(self):
        if self.numero_afiliado:
            return f"{self.numero_afiliado} - {self.nombre or self.codigo_global} ({self.get_role_display()})"
        return f"{self.codigo_global} ({self.get_role_display()})"

class EmpresaBase(models.Model):
    class Tipo(models.TextChoices):
        EFAM = 'EFAM', 'Empresa Familiar'
        EMIL = 'EMIL', 'Empresa de Impacto Local'
        EMPRODEM = 'EMPRODEM', 'Empresa de Producción y Desarrollo Municipal'
        EMPRODEDE = 'EMPRODEDE', 'Empresa de Producción y Desarrollo Departamental'
        EMPRODER = 'EMPRODER', 'Empresa de Producción y Desarrollo Regional'
        EMPRESA_PAIS = 'PAIS', 'Empresa País'
        COCOGUM_CENTRAL = 'CENTRAL', 'COCOGUM Central'

    id = models.BigAutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    nombre = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    codigo_cocogum = models.CharField(max_length=20, unique=True, null=True, blank=True, 
                                     help_text="Código único asignado por COCOGUM Central")
    
    # Estructura jerárquica
    empresa_padre = models.ForeignKey('self', on_delete=models.PROTECT, null=True, blank=True, 
                                     related_name='empresas_hijas')
    participante_principal = models.ForeignKey(Participant, on_delete=models.PROTECT, related_name='empresas_principales')
    
    # Información geográfica
    codigo_cep = models.CharField(max_length=10, null=True, blank=True)
    pais = models.CharField(max_length=3, null=True, blank=True)
    region = models.CharField(max_length=50, null=True, blank=True)
    departamento = models.CharField(max_length=50, null=True, blank=True)
    municipio = models.CharField(max_length=50, null=True, blank=True)
    
    # Software operacional y tokens
    software_version = models.CharField(max_length=20, null=True, blank=True)
    token_m2m = models.CharField(max_length=512, null=True, blank=True, help_text="Token para comunicación M2M")
    fecha_ultimo_software = models.DateTimeField(null=True, blank=True)
    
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


class CentroProduccionComunitario(models.Model):
    """Centro de Producción Comunitario (CPC) - Punto de acreditación de productos/servicios"""
    id = models.BigAutoField(primary_key=True)
    nombre = models.CharField(max_length=255)
    codigo = models.CharField(max_length=20, unique=True)
    
    # Pertenece a Unidad Múltiple de Soluciones
    unidad_multiple_soluciones = models.ForeignKey('UnidadMultipleSoluciones', on_delete=models.PROTECT)
    
    # Administrado por Unidad de Negocios EMPRODEM
    emprodem = models.ForeignKey(EmpresaBase, on_delete=models.PROTECT, 
                                limit_choices_to={'tipo': EmpresaBase.Tipo.EMPRODEM})
    
    # Auditado por Red Comercial Municipal
    red_comercial_municipal = models.ForeignKey('RedComercialMunicipal', on_delete=models.PROTECT)
    
    responsable = models.ForeignKey(Participant, on_delete=models.PROTECT)
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"CPC {self.codigo} - {self.nombre}"


class UnidadMultipleSoluciones(models.Model):
    """Unidad Múltiple de Soluciones - Propietaria de los CPC"""
    id = models.BigAutoField(primary_key=True)
    nombre = models.CharField(max_length=255)
    codigo = models.CharField(max_length=20, unique=True)
    emprodem = models.ForeignKey(EmpresaBase, on_delete=models.PROTECT,
                                limit_choices_to={'tipo': EmpresaBase.Tipo.EMPRODEM})
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"UMS {self.codigo} - {self.nombre}"


class RedComercialMunicipal(models.Model):
    """Red Comercial Municipal - Audita y coordina los CPC"""
    id = models.BigAutoField(primary_key=True)
    nombre = models.CharField(max_length=255)
    codigo_cep = models.CharField(max_length=10, unique=True)
    emprodem = models.ForeignKey(EmpresaBase, on_delete=models.PROTECT,
                                limit_choices_to={'tipo': EmpresaBase.Tipo.EMPRODEM})
    coordinador = models.ForeignKey(Participant, on_delete=models.PROTECT)
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"RCM {self.codigo_cep} - {self.nombre}"


class ProductoServicio(models.Model):
    """Productos tangibles y servicios que respaldan las VAVIR"""
    class TipoRespaldo(models.TextChoices):
        PRODUCTO_TANGIBLE = 'PRODUCTO', 'Producto Tangible'
        SERVICIO_CONTRACTUAL = 'SERVICIO', 'Servicio con Contrato'

    id = models.BigAutoField(primary_key=True)
    nombre = models.CharField(max_length=255)
    descripcion = models.TextField()
    tipo_respaldo = models.CharField(max_length=10, choices=TipoRespaldo.choices)
    
    # Productor responsable
    productor = models.ForeignKey(Participant, on_delete=models.PROTECT, 
                                 limit_choices_to={'role__in': [
                                     'AFI_PROD', 'ASO_PROD', 'SOC_PROD'
                                 ]})
    
    # Precio inicial basado en mercado
    precio_mercado_inicial = models.DecimalField(max_digits=12, decimal_places=2)
    precio_vavir_actual = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Para servicios: información del pagador
    pagador_servicio = models.ForeignKey(Participant, on_delete=models.SET_NULL, 
                                        null=True, blank=True, related_name='servicios_contratados')
    contrato_servicio = models.TextField(null=True, blank=True)
    
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(default=timezone.now)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_respaldo_display()}) - {self.precio_vavir_actual} VAVIR"


class RespaldoVavir(models.Model):
    """Registro de respaldo físico para cada emisión de VAVIR"""
    id = models.BigAutoField(primary_key=True)
    
    # Vinculación con producto/servicio
    producto_servicio = models.ForeignKey(ProductoServicio, on_delete=models.PROTECT)
    cantidad = models.DecimalField(max_digits=10, decimal_places=2)
    valor_vavir_total = models.DecimalField(max_digits=12, decimal_places=2)
    
    # CPC que acepta y registra
    cpc_registro = models.ForeignKey(CentroProduccionComunitario, on_delete=models.PROTECT)
    responsable_aceptacion = models.ForeignKey(Participant, on_delete=models.PROTECT)
    
    # Número de afiliado que recibe las VAVIR
    beneficiario = models.ForeignKey(Participant, on_delete=models.PROTECT, related_name='vavir_recibidas')
    
    # Estados del respaldo
    estado_producto = models.CharField(max_length=20, default='REGISTRADO')  # REGISTRADO, VENDIDO, CONSUMIDO
    fecha_registro = models.DateTimeField(default=timezone.now)
    fecha_salida = models.DateTimeField(null=True, blank=True)
    
    # Trazabilidad
    transaccion_vavir_id = models.CharField(max_length=100, null=True, blank=True)
    verificado_emprodem = models.BooleanField(default=False)
    fecha_verificacion = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Respaldo {self.id}: {self.cantidad} {self.producto_servicio.nombre} = {self.valor_vavir_total} VAVIR"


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


# =============================================================================
# Modelos para Sistema de Validación Cruzada
# =============================================================================

class ValidationStatus(models.TextChoices):
    """Estados de validación cruzada"""
    PENDING_EMPRODEM = 'pending_emprodem', 'Pendiente validación EMPRODEM'
    PENDING_RED = 'pending_red', 'Pendiente validación Red'
    VALIDATED_BOTH = 'validated_both', 'Validado ambos canales'
    DISCREPANCY_DETECTED = 'discrepancy', 'Discrepancia detectada'
    BLOCKED = 'blocked', 'Transacción bloqueada'
    RESOLVED = 'resolved', 'Discrepancia resuelta'


class ValidationChannel(models.TextChoices):
    """Canales de validación"""
    EMPRODEM = 'emprodem', 'Canal EMPRODEM'
    RED_COMERCIAL = 'red_comercial', 'Red Comercial'
    RED_TECNICA = 'red_tecnica', 'Red Técnica'
    RED_COMUNAL = 'red_comunal', 'Red Comunal'


class TransactionValidation(models.Model):
    """
    Registro de validación cruzada para cada transacción VAVIR
    
    Sistema de doble validación:
    - Canal EMPRODEM: Datos desde sistema municipal
    - Canal Red: Validación desde Red Comercial/Técnica/Comunal
    
    Si existe dato de EMPRODEM sin validación Red → Bloqueo automático
    """
    transaction_id = models.CharField(max_length=100, unique=True, db_index=True)
    participant = models.ForeignKey(Participant, on_delete=models.CASCADE)
    
    # Estados de validación por canal
    emprodem_validated = models.BooleanField(default=False)
    emprodem_timestamp = models.DateTimeField(null=True, blank=True)
    emprodem_data = models.JSONField(default=dict)
    
    red_validated = models.BooleanField(default=False)
    red_timestamp = models.DateTimeField(null=True, blank=True)
    red_channel = models.CharField(
        max_length=20, 
        choices=ValidationChannel.choices,
        null=True, blank=True
    )
    red_data = models.JSONField(default=dict)
    
    # Estado general
    status = models.CharField(
        max_length=20,
        choices=ValidationStatus.choices,
        default=ValidationStatus.PENDING_EMPRODEM
    )
    
    # Información de discrepancias
    discrepancy_reason = models.TextField(blank=True)
    resolution_notes = models.TextField(blank=True)
    resolved_by = models.CharField(max_length=100, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['participant', 'status']),
            models.Index(fields=['transaction_id', 'status']),
        ]
        verbose_name = 'Validación Transacción'
        verbose_name_plural = 'Validaciones Transacciones'
    
    def __str__(self):
        return f"Validación {self.transaction_id} - {self.get_status_display()}"
    
    def is_transaction_blocked(self) -> bool:
        """Verifica si la transacción está bloqueada"""
        return self.status in [
            ValidationStatus.DISCREPANCY_DETECTED,
            ValidationStatus.BLOCKED
        ]
    
    def can_process_transaction(self) -> bool:
        """Verifica si la transacción puede procesarse"""
        return self.status == ValidationStatus.VALIDATED_BOTH
    
    def time_since_discrepancy(self):
        """Tiempo transcurrido desde detección de discrepancia"""
        if self.status == ValidationStatus.DISCREPANCY_DETECTED and self.updated_at:
            return timezone.now() - self.updated_at
        return None
