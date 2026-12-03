from functools import wraps

from django.shortcuts import redirect, render

from apps.equipos.services import (
    listar_equipos,
    listar_equipos_operativos,
    listar_tipos_equipo,
    listar_ubicaciones,
)

from apps.piezas.models import Pieza

from apps.usuarios.services import listar_tecnicos
from apps.reportes.services import listar_reportes

from apps.solicitudes.services import (
    listar_solicitudes,
    listar_historial_usuario,
    listar_historial_asignaciones,
)

from apps.usuarios.roles import (
    ROL_ADMINISTRADOR,
    ROL_USUARIO,
    ROL_TECNICO,
)


ROLES_VALIDOS = (
    ROL_ADMINISTRADOR,
    ROL_USUARIO,
    ROL_TECNICO,
)


def destino_por_rol(request):
    """Devuelve la pantalla inicial correspondiente al rol de la sesión."""
    rol = request.session.get("usuario_rol")

    if rol == ROL_ADMINISTRADOR:
        return redirect("admin_home")

    if rol == ROL_USUARIO:
        return redirect("inicio")

    if rol == ROL_TECNICO:
        return redirect("tecnico")

    return redirect("login")


def roles_requeridos(*roles):
    """Protege vistas HTML validando el rol almacenado en la sesión."""
    def decorador(vista):
        @wraps(vista)
        def protegida(request, *args, **kwargs):

            usuario_id = request.session.get("usuario_id")
            rol = request.session.get("usuario_rol")

            if not usuario_id or rol not in ROLES_VALIDOS:
                return redirect("login")

            if rol not in roles:
                return destino_por_rol(request)

            return vista(request, *args, **kwargs)

        return protegida

    return decorador


def requiere_sesion(vista):
    """Exige una sesión válida sin restringir el rol."""
    @wraps(vista)
    def protegida(request, *args, **kwargs):

        usuario_id = request.session.get("usuario_id")
        rol = request.session.get("usuario_rol")

        if not usuario_id or rol not in ROLES_VALIDOS:
            return redirect("login")

        return vista(request, *args, **kwargs)

    return protegida


def inicio(request):
    """Muestra el dashboard únicamente a usuarios autenticados."""
    usuario_id = request.session.get("usuario_id")
    rol = request.session.get("usuario_rol")

    # Los visitantes y las sesiones inválidas deben iniciar sesión.
    if not usuario_id or rol not in ROLES_VALIDOS:
        return redirect("login")

    # Cada rol debe acceder a su propio panel.
    if rol != ROL_USUARIO:
        return destino_por_rol(request)

    equipos = listar_equipos_operativos()

    return render(
        request,
        "index.html",
        {"equipos": equipos},
    )


def login_page(request):
    if request.session.get("usuario_id"):
        return destino_por_rol(request)

    return render(request, "login.html")


def politica_tratamiento_datos(request):
    """
    Muestra la política de tratamiento de datos personales.
    Es una página pública, no requiere autenticación.
    """
    return render(request, "politica_tratamiento_datos.html")


@roles_requeridos(ROL_USUARIO)
def historial(request):
    usuario_id = request.session.get("usuario_id")

    registros = listar_historial_usuario(usuario_id)

    return render(
        request,
        "historial.html",
        {
            "registros": registros,
        },
    )


def equipos(request):
    lista_equipos = listar_equipos_operativos()

    return render(
        request,
        "equipos.html",
        {"equipos": lista_equipos},
    )


@roles_requeridos(ROL_ADMINISTRADOR)
def equipos_admin(request):
    return render(
        request,
        "equipos_admin.html",
        {
            "equipos": listar_equipos(),
            "tipos_equipo": listar_tipos_equipo(),
            "ubicaciones": listar_ubicaciones(),
        },
    )


@roles_requeridos(ROL_ADMINISTRADOR, ROL_TECNICO)
def mantenimientos(request):
    return render(request, "mantenimientos.html")


@requiere_sesion
def perfil(request):
    return render(request, "perfil.html")


@roles_requeridos(ROL_TECNICO)
def perfil_tecnico(request):
    return render(request, "perfil_tecnico.html")



@roles_requeridos(ROL_ADMINISTRADOR, ROL_TECNICO)
def piezas(request):
    from apps.piezas.services import (
        listar_piezas,
        listar_modelos_pieza,
    )
    from apps.piezas.models import Pieza

    return render(
        request,
        "piezas.html",
        {
            "piezas": listar_piezas(),
            "modelos_pieza": listar_modelos_pieza(),
            "es_administrador": (
                request.session.get("usuario_rol") == ROL_ADMINISTRADOR
            ),
            "estados_pieza": Pieza.ESTADOS,
        },
    )



@roles_requeridos(ROL_USUARIO, ROL_ADMINISTRADOR)
def reportes(request):
    return render(request, "reportes.html")


@roles_requeridos(ROL_ADMINISTRADOR)
def reportes_recientes(request):
    return render(
        request,
        "reportes_recientes.html",
        {
            "reportes": listar_reportes(),
            "tecnicos": listar_tecnicos(),
        },
    )


@requiere_sesion
def solicitudes(request):
    return render(request, "solicitudes.html")


@roles_requeridos(ROL_TECNICO)
def tecnico(request):
    return render(request, "tecnico.html")


@roles_requeridos(ROL_ADMINISTRADOR)
def tecnicos_admin(request):
    return render(request, "tecnicos_admin.html")


@roles_requeridos(ROL_ADMINISTRADOR)
def asignaciones(request):
    return render(request, "asignaciones.html")


@roles_requeridos(ROL_ADMINISTRADOR)
def historial_admin(request):
    asignaciones = listar_historial_asignaciones()

    return render(
        request,
        "historial_admin.html",
        {
            "asignaciones": asignaciones,
        },
    )

@roles_requeridos(ROL_ADMINISTRADOR)
def admin_home(request):
    return render(
        request,
        "admin_home.html",
        {"solicitudes": listar_solicitudes()},
    )


@roles_requeridos(ROL_USUARIO, ROL_ADMINISTRADOR)
def crear_solicitud(request):
    return render(request, "crear_solicitud.html")
