
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.usuarios.permissions import EsUsuarioAutenticado
from apps.usuarios.roles import (
    ROL_ADMINISTRADOR,
    ROL_TECNICO,
)

from .models import ModeloPieza, Pieza
from .serializers import PiezaSerializer, TipoPiezaSerializer
from .services import (
    listar_piezas,
    listar_tipos_pieza,
    obtener_pieza,
    crear_pieza,
    actualizar_pieza,
    dar_de_baja_pieza,
)


class PiezaListView(APIView):
    permission_classes = [EsUsuarioAutenticado]

    def get(self, request):
        rol = request.session.get("usuario_rol")

        if rol not in (ROL_ADMINISTRADOR, ROL_TECNICO):
            return Response(
                {"detail": "No tienes permisos para consultar el inventario de piezas."},
                status=status.HTTP_403_FORBIDDEN,
            )

        return Response(PiezaSerializer(listar_piezas(), many=True).data)


class TipoPiezaListView(APIView):
    permission_classes = [EsUsuarioAutenticado]

    def get(self, request):
        rol = request.session.get("usuario_rol")

        if rol not in (ROL_ADMINISTRADOR, ROL_TECNICO):
            return Response(
                {"detail": "No tienes permisos para consultar los tipos de piezas."},
                status=status.HTTP_403_FORBIDDEN,
            )

        return Response(
            TipoPiezaSerializer(listar_tipos_pieza(), many=True).data
        )


class PiezaDetailView(APIView):
    permission_classes = [EsUsuarioAutenticado]

    def get(self, request, id_pieza):
        rol = request.session.get("usuario_rol")

        if rol not in (ROL_ADMINISTRADOR, ROL_TECNICO):
            return Response(
                {"detail": "No tienes permisos para consultar esta pieza."},
                status=status.HTTP_403_FORBIDDEN,
            )

        pieza = obtener_pieza(id_pieza)

        if pieza is None:
            return Response(
                {"detail": "Pieza no encontrada."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(PiezaSerializer(pieza).data)


@require_POST
def gestionar_pieza(request):
    if not request.session.get("usuario_id"):
        return redirect("login")

    if request.session.get("usuario_rol") != ROL_ADMINISTRADOR:
        messages.error(request, "No tienes permisos para gestionar piezas.")
        return redirect("piezas")

    accion = request.POST.get("accion", "").strip()

    if accion == "baja":
        id_pieza = request.POST.get("id_pieza", "").strip()

        try:
            resultado = dar_de_baja_pieza(int(id_pieza))
        except (ValueError, TypeError):
            resultado = False

        if resultado:
            messages.success(
                request,
                "La pieza fue dada de baja. Su historial se conservó.",
            )
        else:
            messages.error(
                request,
                "No se encontró la pieza o ya estaba dada de baja.",
            )

        return redirect("piezas")

    if accion not in ("agregar", "actualizar"):
        messages.error(request, "La operación solicitada no es válida.")
        return redirect("piezas")

    id_modelo = request.POST.get("id_modelo", "").strip()
    numero_serie = request.POST.get("numero_serie", "").strip()
    estado = request.POST.get("estado", "").strip()

    if not id_modelo or not ModeloPieza.objects.filter(
        pk=id_modelo
    ).exists():
        messages.error(request, "Selecciona un modelo de pieza válido.")
        return redirect("piezas")

    if estado not in dict(Pieza.ESTADOS):
        messages.error(request, "El estado seleccionado no es válido.")
        return redirect("piezas")

    try:
        with transaction.atomic():
            if accion == "agregar":
                crear_pieza(
                    id_modelo=id_modelo,
                    numero_serie=numero_serie,
                    estado=estado,
                )
                messages.success(request, "Pieza registrada correctamente.")

            else:
                id_pieza = request.POST.get("id_pieza", "").strip()

                try:
                    id_pieza = int(id_pieza)
                except (ValueError, TypeError):
                    messages.error(request, "El identificador de la pieza no es válido.")
                    return redirect("piezas")

                pieza = actualizar_pieza(
                    id_pieza=id_pieza,
                    id_modelo=id_modelo,
                    numero_serie=numero_serie,
                    estado=estado,
                )

                if pieza is None:
                    messages.error(
                        request,
                        "No se encontró la pieza o ya fue dada de baja.",
                    )
                else:
                    messages.success(request, "Pieza actualizada correctamente.")

    except IntegrityError:
        messages.error(
            request,
            "No se pudo guardar la pieza. Comprueba los datos e inténtalo nuevamente.",
        )

    return redirect("piezas")
