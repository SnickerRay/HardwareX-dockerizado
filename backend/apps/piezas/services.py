
from django.db import transaction

from .models import (
    Marca,
    TipoPieza,
    ModeloPieza,
    Pieza,
    HistorialPieza,
)


def listar_piezas():
    return (
        Pieza.objects
        .select_related(
            "id_modelo_fk",
            "id_modelo_fk__id_marca_fk",
            "id_modelo_fk__id_tipo_pieza_fk",
        )
        .order_by("id_pieza")
    )


def listar_tipos_pieza():
    return TipoPieza.objects.all().order_by("nombre")


def listar_marcas():
    return Marca.objects.all().order_by("nombre_marca")


def listar_modelos_pieza():
    return (
        ModeloPieza.objects
        .select_related(
            "id_marca_fk",
            "id_tipo_pieza_fk",
        )
        .order_by("nombre_modelo")
    )


def obtener_pieza(id_pieza):
    return (
        listar_piezas()
        .filter(id_pieza=id_pieza)
        .first()
    )


def crear_pieza(id_modelo, numero_serie, estado):
    return Pieza.objects.create(
        id_modelo_fk_id=id_modelo,
        numero_serie=numero_serie or None,
        estado=estado,
    )


def actualizar_pieza(id_pieza, id_modelo, numero_serie, estado):
    pieza = obtener_pieza(id_pieza)

    if pieza is None or pieza.estado == "desechada":
        return None

    pieza.id_modelo_fk_id = id_modelo
    pieza.numero_serie = numero_serie or None
    pieza.estado = estado

    pieza.save(
        update_fields=(
            "id_modelo_fk",
            "numero_serie",
            "estado",
        )
    )

    return pieza


@transaction.atomic
def dar_de_baja_pieza(id_pieza):
    pieza = obtener_pieza(id_pieza)

    if pieza is None or pieza.estado == "desechada":
        return False

    pieza.estado = "desechada"
    pieza.save(update_fields=["estado"])

    HistorialPieza.objects.create(
        id_pieza_fk=pieza,
        motivo="baja",
    )

    return True
