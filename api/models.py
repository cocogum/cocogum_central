from django.db import models
import uuid


class BilleteraVavir(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario_id = models.CharField(max_length=255, unique=True, db_index=True)
    saldo = models.DecimalField(max_digits=19, decimal_places=4, default=0.0)
    moneda = models.CharField(max_length=10, default='Vavir')
    creada_en = models.DateTimeField(auto_now_add=True)
    actualizada_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Billetera de {self.usuario_id} - Saldo: {self.saldo} {self.moneda}"

# Modelo para profesiones y habilidades


class Profesion(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)

    def __str__(self):
        return self.nombre

# Modelo para contratos y ofertas de servicio


class ContratoServicio(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    identificacion_unica = models.CharField(max_length=255, db_index=True)
    tipo = models.CharField(max_length=100)
    descripcion = models.TextField()
    pagador = models.CharField(max_length=255)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=50, default='activo')

    def __str__(self):
        return f"Contrato {self.tipo} - {self.identificacion_unica}"

# Modelo para productos


class Producto(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=255)
    productor_id = models.CharField(max_length=255, db_index=True)
    ubicacion = models.CharField(max_length=255)
    cantidad = models.DecimalField(max_digits=12, decimal_places=2)
    referencia_ampliada = models.CharField(max_length=255, blank=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=50, default='disponible')

    def __str__(self):
        return f"{self.nombre} ({self.productor_id})"

# Modelo para redes


class Red(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    pais = models.CharField(max_length=255)
    estado = models.CharField(max_length=50, default='activo')
    cep = models.CharField(max_length=20)
    comunidad = models.CharField(max_length=255)
    municipio = models.CharField(max_length=255)
    departamento = models.CharField(max_length=255)
    region = models.CharField(max_length=255)
    pais = models.CharField(max_length=255)
    contacto = models.CharField(max_length=255, blank=True)
    estado = models.CharField(max_length=50, default='activo')
    fecha_ingreso = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nombre} ({self.identificacion_unica})"

        class PerfilProfesional(models.Model):
            usuario = models.ForeignKey('UsuarioCentral', on_delete=models.CASCADE)
            profesion_codigo = models.CharField(max_length=20)
            profesion_nombre = models.CharField(max_length=100)
            conocimiento = models.CharField(max_length=20, choices=[('excelente','Excelente'),('bueno','Bueno'),('regular','Regular')])
            experiencia = models.CharField(max_length=20, choices=[('alta','Alta'),('media','Media'),('baja','Baja')])
            habilidades = models.CharField(max_length=50, choices=[('fisicas','Físicas'),('mentales','Mentales'),('tradicion','Por tradición')])
            fecha_registro = models.DateTimeField(auto_now_add=True)

            def __str__(self):
                return f"{self.usuario.identificacion_unica} - {self.profesion_nombre}"
