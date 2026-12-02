
from django.urls import path

from .views import (
    PiezaDetailView,
    PiezaListView,
    TipoPiezaListView,
    gestionar_pieza,
)

urlpatterns = [
    path(
        "",
        PiezaListView.as_view(),
        name="piezas_api",
    ),
    path(
        "tipos/",
        TipoPiezaListView.as_view(),
        name="tipos_pieza_api",
    ),
    path(
        "<int:id_pieza>/",
        PiezaDetailView.as_view(),
        name="pieza_detail_api",
    ),
    path(
        "gestionar/",
        gestionar_pieza,
        name="gestionar_pieza",
    ),
]
