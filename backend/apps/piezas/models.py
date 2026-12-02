
from django.db import models


class Marca(models.Model):
    id_marca = models.AutoField(primary_key=True)
    nombre_marca = models.CharField(max_length=100)

    class Meta:
        managed = False
        db_table = "marca"

    def __str__(self):
        return self.nombre_marca


class TipoPieza(models.Model):
    id_tipo_pieza = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=50)
    descripcion = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "tipo_pieza"

    def __str__(self):
        return self.nombre


class ModeloPieza(models.Model):
    id_modelo = models.AutoField(primary_key=True)

    id_marca_fk = models.ForeignKey(
        Marca,
        on_delete=models.DO_NOTHING,
        db_column="id_marca_fk",
        related_name="modelos_pieza",
    )

    id_tipo_pieza_fk = models.ForeignKey(
        TipoPieza,
        on_delete=models.DO_NOTHING,
        db_column="id_tipo_pieza_fk",
        related_name="modelos",
    )

    nombre_modelo = models.CharField(max_length=100)
    especificaciones = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "modelo_pieza"

    def __str__(self):
        return self.nombre_modelo


class Pieza(models.Model):
    ESTADOS = (
        ("en_equipo", "En equipo"),
        ("stock", "En stock"),
        ("dañada", "Dañada"),
        ("desechada", "Desechada"),
    )

    id_pieza = models.AutoField(primary_key=True)

    id_modelo_fk = models.ForeignKey(
        ModeloPieza,
        on_delete=models.DO_NOTHING,
        db_column="id_modelo_fk",
        related_name="piezas",
    )

    numero_serie = models.CharField(
        max_length=100,
        null=True,
        blank=True,
    )

    estado = models.CharField(max_length=20, choices=ESTADOS)

    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "pieza"

    def __str__(self):
        return self.numero_serie or f"Pieza {self.id_pieza}"


class HistorialPieza(models.Model):
    MOTIVOS = (
        ("instalacion", "Instalación"),
        ("retiro", "Retiro"),
        ("cambio", "Cambio"),
        ("baja", "Baja"),
    )

    id_historial = models.AutoField(primary_key=True)

    id_pieza_fk = models.ForeignKey(
        Pieza,
        on_delete=models.DO_NOTHING,
        db_column="id_pieza_fk",
        related_name="historial",
    )

    id_equipo_origen_fk = models.IntegerField(null=True, blank=True)
    id_equipo_destino_fk = models.IntegerField(null=True, blank=True)

    fecha_cambio = models.DateTimeField(auto_now_add=True)

    motivo = models.CharField(
        max_length=20,
        choices=MOTIVOS,
        null=True,
        blank=True,
    )

    id_mantenimiento_fk = models.IntegerField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "historial_pieza"

    def __str__(self):
        return f"Historial de pieza {self.id_pieza_fk_id}"
