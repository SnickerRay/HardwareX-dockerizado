import re
from datetime import date

from django.contrib.auth.hashers import make_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction

from apps.usuarios.models import Usuario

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
    """
    Permite al técnico consultar y actualizar sus datos personales.
    No permite modificar la contraseña ni el rol.
    """

    usuario_id = request.session.get("usuario_id")

    try:
        usuario = Usuario.objects.get(
            id_usuario=usuario_id,
            id_rol_fk=ROL_TECNICO,
        )
    except Usuario.DoesNotExist:
        return redirect("login")

    contexto = {
        "usuario": usuario,
        "error": None,
        "exito": None,
    }

    if request.method == "GET":
        return render(
            request,
            "perfil_tecnico.html",
            contexto,
        )

    if request.method == "POST":

        nombres = request.POST.get("nombres", "").strip()
        apellidos = request.POST.get("apellidos", "").strip()
        numero_tel = request.POST.get("numero_tel", "").strip()
        nombre_usuario = request.POST.get(
            "nombre_usuario",
            "",
        ).strip()
        email = request.POST.get("email", "").strip()
        fecha_nacimiento = request.POST.get(
            "fecha_nacimiento",
            "",
        ).strip()

        contexto["datos_formulario"] = {
            "nombres": nombres,
            "apellidos": apellidos,
            "numero_tel": numero_tel,
            "nombre_usuario": nombre_usuario,
            "email": email,
            "fecha_nacimiento": fecha_nacimiento,
        }

        def responder_error(mensaje):
            contexto["error"] = mensaje
            return render(
                request,
                "perfil_tecnico.html",
                contexto,
                status=400,
            )

        # VALIDAR CAMPOS OBLIGATORIOS

        if not all([
            nombres,
            apellidos,
            numero_tel,
            nombre_usuario,
            email,
            fecha_nacimiento,
        ]):
            return responder_error(
                "Todos los campos son obligatorios."
            )

        # VALIDAR NOMBRES Y APELLIDOS

        patron_nombres = r"[A-Za-zÁÉÍÓÚáéíóúÑñÜü\s'-]{2,100}"

        if not re.fullmatch(patron_nombres, nombres):
            return responder_error(
                "Ingresa nombres válidos."
            )

        if not re.fullmatch(patron_nombres, apellidos):
            return responder_error(
                "Ingresa apellidos válidos."
            )

        # VALIDAR TELÉFONO

        if not re.fullmatch(r"[+0-9()\s-]{7,20}", numero_tel):
            return responder_error(
                "Ingresa un número de teléfono válido."
            )

        # VALIDAR NOMBRE DE USUARIO

        if (
            len(nombre_usuario) < 3
            or len(nombre_usuario) > 50
            or not re.fullmatch(r"[A-Za-z0-9_.-]+", nombre_usuario)
        ):
            return responder_error(
                "El nombre de usuario debe tener entre 3 y 50 caracteres "
                "y utilizar únicamente letras, números, puntos, guiones "
                "o guiones bajos."
            )

        # VALIDAR CORREO

        try:
            validate_email(email)
        except ValidationError:
            return responder_error(
                "Ingresa un correo electrónico válido."
            )

        if len(email) > 100:
            return responder_error(
                "El correo no puede superar los 100 caracteres."
            )

        # VALIDAR FECHA DE NACIMIENTO

        try:
            fecha_validada = date.fromisoformat(fecha_nacimiento)
        except ValueError:
            return responder_error(
                "Ingresa una fecha de nacimiento válida."
            )

        if fecha_validada > date.today():
            return responder_error(
                "La fecha de nacimiento no puede ser futura."
            )

        # COMPROBAR DATOS DUPLICADOS

        if Usuario.objects.filter(
            email=email
        ).exclude(
            id_usuario=usuario.id_usuario
        ).exists():
            return responder_error(
                "El correo electrónico ya está registrado."
            )

        if Usuario.objects.filter(
            nombre_usuario=nombre_usuario
        ).exclude(
            id_usuario=usuario.id_usuario
        ).exists():
            return responder_error(
                "El nombre de usuario ya está registrado."
            )

        # ACTUALIZAR DATOS DEL TÉCNICO

        usuario.nombres = nombres
        usuario.apellidos = apellidos
        usuario.numero_tel = numero_tel
        usuario.nombre_usuario = nombre_usuario
        usuario.email = email
        usuario.fecha_nacimiento = fecha_validada

        usuario.save(
            update_fields=[
                "nombres",
                "apellidos",
                "numero_tel",
                "nombre_usuario",
                "email",
                "fecha_nacimiento",
            ]
        )

        # ACTUALIZAR DATOS ALMACENADOS EN LA SESIÓN

        request.session["usuario_nombre"] = nombres
        request.session["usuario_email"] = email

        contexto["usuario"] = usuario
        contexto["datos_formulario"] = {}
        contexto["exito"] = (
            "Tus datos personales se actualizaron correctamente."
        )

        return render(
            request,
            "perfil_tecnico.html",
            contexto,
        )

    return render(
        request,
        "perfil_tecnico.html",
        contexto,
    )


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


@roles_requeridos(ROL_ADMINISTRADOR)
def crear_cuenta_admin(request):
    """
    Permite al administrador crear cuentas con roles autorizados.
    """

    if request.method == "GET":
        return render(request, "crear_cuenta_admin.html")

    nombres = request.POST.get("nombres", "").strip()
    apellidos = request.POST.get("apellidos", "").strip()
    numero_tel = request.POST.get("numero_tel", "").strip()
    nombre_usuario = request.POST.get("nombre_usuario", "").strip()
    email = request.POST.get("email", "").strip()
    fecha_nacimiento = request.POST.get("fecha_nacimiento", "").strip()
    clave = request.POST.get("clave", "")
    rol_seleccionado = request.POST.get("id_rol_fk", "").strip()

    datos_formulario = {
        "nombres": nombres,
        "apellidos": apellidos,
        "numero_tel": numero_tel,
        "nombre_usuario": nombre_usuario,
        "email": email,
        "fecha_nacimiento": fecha_nacimiento,
        "id_rol_fk": rol_seleccionado,
    }

    contexto = {
        "datos_formulario": datos_formulario,
        "error": None,
    }

    def responder_error(mensaje):
        contexto["error"] = mensaje
        return render(
            request,
            "crear_cuenta_admin.html",
            contexto,
            status=400,
        )

    # VALIDAR CAMPOS OBLIGATORIOS

    if not all([
        nombres,
        apellidos,
        numero_tel,
        nombre_usuario,
        email,
        fecha_nacimiento,
        clave,
        rol_seleccionado,
    ]):
        return responder_error(
            "Todos los campos son obligatorios."
        )

    # VALIDAR NOMBRES Y APELLIDOS

    patron_nombres = r"[A-Za-zÁÉÍÓÚáéíóúÑñÜü\s'-]{2,100}"

    if not re.fullmatch(patron_nombres, nombres):
        return responder_error("Ingresa nombres válidos.")

    if not re.fullmatch(patron_nombres, apellidos):
        return responder_error("Ingresa apellidos válidos.")

    # VALIDAR TELÉFONO

    if not re.fullmatch(r"[+0-9()\s-]{7,20}", numero_tel):
        return responder_error(
            "Ingresa un número de teléfono válido."
        )

    # VALIDAR NOMBRE DE USUARIO

    if (
        len(nombre_usuario) < 3
        or len(nombre_usuario) > 50
        or not re.fullmatch(r"[A-Za-z0-9_.-]+", nombre_usuario)
    ):
        return responder_error(
            "El nombre de usuario debe tener entre 3 y 50 caracteres "
            "y utilizar únicamente letras, números, puntos, guiones "
            "o guiones bajos."
        )

    # VALIDAR CORREO

    try:
        validate_email(email)
    except ValidationError:
        return responder_error(
            "Ingresa un correo electrónico válido."
        )

    if len(email) > 100:
        return responder_error(
            "El correo no puede superar los 100 caracteres."
        )

    # VALIDAR FECHA DE NACIMIENTO

    try:
        fecha_validada = date.fromisoformat(fecha_nacimiento)
    except ValueError:
        return responder_error(
            "Ingresa una fecha de nacimiento válida."
        )

    if fecha_validada > date.today():
        return responder_error(
            "La fecha de nacimiento no puede ser futura."
        )

    # VALIDAR CONTRASEÑA

    if len(clave) < 8 or len(clave) > 128:
        return responder_error(
            "La contraseña debe tener entre 8 y 128 caracteres."
        )

    # VALIDAR ROL

    try:
        rol = int(rol_seleccionado)
    except (TypeError, ValueError):
        return responder_error("Selecciona un rol válido.")

    if rol not in ROLES_VALIDOS:
        return responder_error("El rol seleccionado no está permitido.")

    # COMPROBAR DATOS DUPLICADOS

    if Usuario.objects.filter(email=email).exists():
        return responder_error(
            "El correo electrónico ya está registrado."
        )

    if Usuario.objects.filter(nombre_usuario=nombre_usuario).exists():
        return responder_error(
            "El nombre de usuario ya está registrado."
        )

    # CREAR CUENTA

    try:
        with transaction.atomic():
            Usuario.objects.create(
                nombres=nombres,
                apellidos=apellidos,
                numero_tel=numero_tel,
                nombre_usuario=nombre_usuario,
                email=email,
                fecha_nacimiento=fecha_validada,
                clave=make_password(clave),
                id_rol_fk=rol,
            )

    except IntegrityError:
        return responder_error(
            "No fue posible crear la cuenta. "
            "Verifica que el correo y el usuario no estén registrados."
        )

    contexto = {
        "exito": "La cuenta se creó correctamente.",
        "datos_formulario": {},
    }

    return render(
        request,
        "crear_cuenta_admin.html",
        contexto,
    )