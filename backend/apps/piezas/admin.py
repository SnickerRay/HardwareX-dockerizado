
from django.contrib import admin

from .models import (
    Marca,
    TipoPieza,
    ModeloPieza,
    Pieza,
    HistorialPieza,
)


@admin.register(Marca)
class MarcaAdmin(admin.ModelAdmin):
    list_display = (
        "id_marca",
        "nombre_marca",
    )


@admin.register(TipoPieza)
class TipoPiezaAdmin(admin.ModelAdmin):
    list_display = (
        "id_tipo_pieza",
        "nombre",
        "descripcion",
    )


@admin.register(ModeloPieza)
class ModeloPiezaAdmin(admin.ModelAdmin):
    list_display = (
        "id_modelo",
        "nombre_modelo",
        "id_marca_fk",
        "id_tipo_pieza_fk",
    )


@admin.register(Pieza)
class PiezaAdmin(admin.ModelAdmin):
    list_display = (
        "id_pieza",
        "id_modelo_fk",
        "numero_serie",
        "estado",
        "fecha_registro",
    )


@admin.register(HistorialPieza)
class HistorialPiezaAdmin(admin.ModelAdmin):
    list_display = (
        "id_historial",
        "id_pieza_fk",
        "fecha_cambio",
        "motivo",
    )
