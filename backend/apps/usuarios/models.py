from django.db import models
from django.utils import timezone


class Usuario(models.Model):
    id_usuario = models.AutoField(primary_key=True)
    clave = models.CharField(max_length=255)
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    numero_tel = models.CharField(max_length=20, null=True, blank=True)
    nombre_usuario = models.CharField(max_length=50, unique=True)
    email = models.CharField(max_length=100, unique=True)
    fecha_nacimiento = models.DateField(null=True, blank=True)
    id_rol_fk = models.IntegerField()

    class Meta:
        managed = False
        db_table = "usuario"

    def __str__(self):
        return self.nombre_usuario
class ConsentimientoTratamiento(models.Model):
    id_consentimiento = models.AutoField(primary_key=True)
    id_usuario = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        db_column="id_usuario_fk",
        related_name="consentimientos",
    )
    aceptado = models.BooleanField()
    fecha_aceptacion = models.DateTimeField(default=timezone.now)
    version_politica = models.CharField(max_length=20)
    class Meta:
        managed = False
        db_table = "consentimiento_tratamiento"

    def __str__(self):
        return (
            f"Consentimiento {self.id_consentimiento} "
            f"- Usuario {self.id_usuario_id}"
        )