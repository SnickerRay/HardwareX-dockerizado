
import hashlib
import logging
import re
from datetime import date

from django.contrib.auth import logout
from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.shortcuts import redirect, render

from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.crypto import constant_time_compare

from django.db import transaction
from django.utils import timezone

from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ConsentimientoTratamiento, Usuario
from .services import (
    revocar_sesiones_usuario,
    autenticar_usuario,
    obtener_usuario,
    iniciar_sesion_unica,
)
from .permissions import EsUsuarioAutenticado, EsUsuarioPropietario
from .roles import (
    ROL_ADMINISTRADOR,
    ROL_USUARIO,
    ROL_TECNICO,
)

# ==========================================
# CONFIGURACION Y REGISTRO DE ERRORES
# ==========================================

logger = logging.getLogger(__name__)

MAX_INTENTOS_LOGIN = 3
TIEMPO_BLOQUEO_LOGIN = 15 * 60

VERSION_POLITICA_TRATAMIENTO = "1.0"


# ==========================================
# LOGIN
# ==========================================


# ==========================================
# RECUPERACIÓN DE CONTRASEÑA
# ==========================================

PASSWORD_RESET_SALT = "hardwarex.password-reset"

MAX_SOLICITUDES_RECUPERACION = 3
TIEMPO_BLOQUEO_RECUPERACION = 15 * 60


def _puede_solicitar_recuperacion(email, ip):
    identificador = f"{ip}:{email.lower().strip()}"

    identificador_hash = hashlib.sha256(
        identificador.encode("utf-8")
    ).hexdigest()

    clave_cache = f"password_reset_{identificador_hash}"

    if cache.add(
        clave_cache,
        1,
        timeout=TIEMPO_BLOQUEO_RECUPERACION,
    ):
        return True

    try:
        solicitudes = cache.incr(clave_cache)
    except ValueError:
        cache.set(
            clave_cache,
            1,
            timeout=TIEMPO_BLOQUEO_RECUPERACION,
        )
        return True

    if solicitudes <= MAX_SOLICITUDES_RECUPERACION:
        cache.touch(
            clave_cache,
            timeout=TIEMPO_BLOQUEO_RECUPERACION,
        )
        return True

    return False

def password_reset_request(request):
    mensaje = (
        "Si el correo está registrado, recibirás un enlace "
        "para restablecer tu contraseña."
    )

    if request.method == "POST":
        email = request.POST.get("email", "").strip()

        try:
            validate_email(email)
        except ValidationError:
            # La respuesta es idéntica para evitar revelar cuentas.
            return render(
                request,
                "password_reset_request.html",
                {"mensaje": mensaje, "enviado": True},
            )

        ip = request.META.get("REMOTE_ADDR", "desconocida")

        if not _puede_solicitar_recuperacion(email, ip):
            return render(
                request,
                "password_reset_request.html",
                {"mensaje": mensaje, "enviado": True},
            )

        usuario = Usuario.objects.filter(email__iexact=email).first()

        if usuario:
            token = signing.dumps(
                {
                    "uid": usuario.id_usuario,
                    "password_hash": usuario.clave,
                },
                salt=PASSWORD_RESET_SALT,
            )

            url = request.build_absolute_uri(
                reverse(
                    "password_reset_confirm",
                    kwargs={"token": token},
                )
            )

            asunto = "Restablecimiento de contraseña - HardwareX"
            contenido = (
                f"Hola {usuario.nombres},\n\n"
                "Recibimos una solicitud para restablecer tu contraseña.\n\n"
                f"Usa este enlace para crear una nueva contraseña:\n{url}\n\n"
                "El enlace vence en 30 minutos y solo puede utilizarse "
                "una vez.\n\n"
                "Si no solicitaste este cambio, ignora este mensaje.\n\n"
                "Equipo HardwareX"
            )

            try:
                send_mail(
                    asunto,
                    contenido,
                    None,
                    [usuario.email],
                    fail_silently=False,
                )
            except Exception:
                logger.exception(
                    "No fue posible enviar el correo de recuperación."
                )

        return render(
            request,
            "password_reset_request.html",
            {"mensaje": mensaje, "enviado": True},
        )

    return render(request, "password_reset_request.html")


def password_reset_confirm(request, token):
    try:
        datos = signing.loads(
            token,
            salt=PASSWORD_RESET_SALT,
            max_age=1800,
        )

        usuario = Usuario.objects.get(id_usuario=datos["uid"])

        token_valido = constant_time_compare(
            usuario.clave,
            datos["password_hash"],
        )

    except (
        signing.BadSignature,
        signing.SignatureExpired,
        Usuario.DoesNotExist,
        KeyError,
        TypeError,
    ):
        usuario = None
        token_valido = False

    if not token_valido:
        return render(
            request,
            "password_reset_confirm.html",
            {
                "token_valido": False,
                "mensaje": (
                    "El enlace no es válido, ya fue utilizado "
                    "o ha vencido. Solicita uno nuevo."
                ),
            },
        )

    if request.method == "POST":
        nueva_clave = request.POST.get("password", "")
        confirmar_clave = request.POST.get("confirm_password", "")

        if not nueva_clave or not confirmar_clave:
            error = "Debes completar ambos campos."
        elif nueva_clave != confirmar_clave:
            error = "Las contraseñas no coinciden."
        else:
            try:
                validate_password(nueva_clave, user=usuario)
            except ValidationError as exc:
                error = " ".join(exc.messages)
            else:
                usuario.clave = make_password(nueva_clave)
                usuario.save(update_fields=["clave"])

                revocar_sesiones_usuario(usuario)

                return render(
                    request,
                    "password_reset_confirm.html",
                    {
                        "completado": True,
                        "mensaje": (
                            "Tu contraseña se actualizó correctamente. "
                            "Ya puedes iniciar sesión."
                        ),
                    },
                )

        return render(
            request,
            "password_reset_confirm.html",
            {
                "token_valido": True,
                "token": token,
                "error": error,
            },
        )

    return render(
        request,
        "password_reset_confirm.html",
        {
            "token_valido": True,
            "token": token,
        },
    )

class LoginView(APIView):

    @staticmethod
    def _destino_por_rol(request):
        rol = request.session.get("usuario_rol")

        if rol == ROL_ADMINISTRADOR:
            return redirect("admin_home")

        if rol == ROL_USUARIO:
            return redirect("inicio")

        if rol == ROL_TECNICO:
            return redirect("tecnico")

        return redirect("login")

    @staticmethod
    def _obtener_clave_bloqueo(email, ip):
        identificador = f"{ip}:{email.lower().strip()}"

        identificador_hash = hashlib.sha256(
            identificador.encode("utf-8")
        ).hexdigest()

        return f"login_intentos_{identificador_hash}"

    @staticmethod
    def _registrar_intento_fallido(clave_cache):
        if cache.add(
            clave_cache,
            1,
            timeout=TIEMPO_BLOQUEO_LOGIN,
        ):
            return 1

        try:
            intentos = cache.incr(clave_cache)

        except ValueError:
            cache.set(
                clave_cache,
                1,
                timeout=TIEMPO_BLOQUEO_LOGIN,
            )
            return 1

        cache.touch(
            clave_cache,
            timeout=TIEMPO_BLOQUEO_LOGIN,
        )

        return intentos

    def get(self, request):

        if request.session.get("usuario_id"):
            return self._destino_por_rol(request)

        return render(
            request,
            "login.html",
        )

    def post(self, request):

        email = request.POST.get("email", "").strip()
        clave = request.POST.get("clave", "").strip()

        if not email or not clave:
            return render(
                request,
                "login.html",
                {
                    "error": "Debes ingresar correo y contraseña."
                },
            )

        # IDENTIFICAR CORREO E IP

        ip = request.META.get(
            "REMOTE_ADDR",
            "desconocida",
        )

        clave_cache = self._obtener_clave_bloqueo(
            email,
            ip,
        )

        # VERIFICAR SI ESTA BLOQUEADO

        intentos = cache.get(
            clave_cache,
            0,
        )

        if intentos >= MAX_INTENTOS_LOGIN:
            return render(
                request,
                "login.html",
                {
                    "error": "Correo o contraseña incorrectos."
                },
            )

        # AUTENTICAR USUARIO

        try:
            usuario = autenticar_usuario(
                email,
                clave,
            )

        except Exception:
            logger.exception(
                "Error inesperado durante la autenticación."
            )

            return render(
                request,
                "login.html",
                {
                    "error": (
                        "No fue posible iniciar sesión. "
                        "Inténtalo nuevamente."
                    )
                },
            )

        if usuario is None:

            self._registrar_intento_fallido(
                clave_cache,
            )

            return render(
                request,
                "login.html",
                {
                    "error": "Correo o contraseña incorrectos."
                },
            )

        # Reiniciar intentos fallidos tras autenticar correctamente.
        cache.delete(clave_cache)

        # Impedir sesiones simultáneas para la misma cuenta.
        if not iniciar_sesion_unica(request, usuario):
            return render(
                request,
                "login.html",
                {
                    "error": (
                        "Esta cuenta ya tiene una sesión activa. "
                        "Cierra la sesión en el otro dispositivo "
                        "antes de volver a ingresar."
                    )
                },
            )

        return self._destino_por_rol(request)


# ==========================================
# REGISTRO
# ==========================================

class RegisterView(APIView):

    def get(self, request):

        return render(
            request,
            "login.html",
        )

    def post(self, request):

        nombres = request.POST.get(
            "nombres",
            "",
        ).strip()

        apellidos = request.POST.get(
            "apellidos",
            "",
        ).strip()

        numero_tel = request.POST.get(
            "numero_tel",
            "",
        ).strip()

        nombre_usuario = request.POST.get(
            "nombre_usuario",
            "",
        ).strip()

        email = request.POST.get(
            "email",
            "",
        ).strip()

        fecha_nacimiento = request.POST.get(
            "fecha_nacimiento",
            "",
        ).strip()

        clave = request.POST.get(
            "clave",
            "",
        ).strip()

        # VALIDAR CAMPOS

        if not all([
            nombres,
            apellidos,
            numero_tel,
            nombre_usuario,
            email,
            fecha_nacimiento,
            clave,
        ]):
            return render(
                request,
                "login.html",
                {
                    "error_registro": (
                        "Todos los campos son obligatorios."
                    )
                },
            )

        if not re.fullmatch(
            r"[A-Za-zÁÉÍÓÚáéíóúÑñÜü\s'-]{2,100}",
            nombres,
        ):
            return render(
                request,
                "login.html",
                {
                    "error_registro": (
                        "Ingresa nombres válidos "
                        "(solo letras y espacios)."
                    )
                },
            )

        if not re.fullmatch(
            r"[A-Za-zÁÉÍÓÚáéíóúÑñÜü\s'-]{2,100}",
            apellidos,
        ):
            return render(
                request,
                "login.html",
                {
                    "error_registro": (
                        "Ingresa apellidos válidos "
                        "(solo letras y espacios)."
                    )
                },
            )

        if not re.fullmatch(
            r"[+0-9()\s-]{7,20}",
            numero_tel,
        ):
            return render(
                request,
                "login.html",
                {
                    "error_registro": (
                        "Ingresa un número de teléfono válido."
                    )
                },
            )

        # VALIDAR NOMBRE DE USUARIO

        if not nombre_usuario:
            return render(
                request,
                "login.html",
                {
                    "error_registro": (
                        "El nombre de usuario es obligatorio."
                    )
                },
            )

        if len(nombre_usuario) > 50:
            return render(
                request,
                "login.html",
                {
                    "error_registro": (
                        "El nombre de usuario no puede superar 50 caracteres."
                    )
                },
            )

        # VALIDAR CORREO

        try:
            validate_email(email)

        except ValidationError:
            return render(
                request,
                "login.html",
                {
                    "error_registro": (
                        "Ingresa un correo electrónico válido."
                    )
                },
            )

        # VALIDAR FECHA DE NACIMIENTO

        try:
            fecha_nacimiento_valida = date.fromisoformat(
                fecha_nacimiento,
            )

        except ValueError:
            return render(
                request,
                "login.html",
                {
                    "error_registro": (
                        "Ingresa una fecha de nacimiento válida."
                    )
                },
            )

        if fecha_nacimiento_valida > date.today():
            return render(
                request,
                "login.html",
                {
                    "error_registro": (
                        "La fecha de nacimiento no puede ser futura."
                    )
                },
            )

        # VALIDAR CONTRASEÑA

        if len(clave) < 8 or len(clave) > 128:
            return render(
                request,
                "login.html",
                {
                    "error_registro": (
                        "La contraseña debe tener entre "
                        "8 y 128 caracteres."
                    )
                },
            )


        # VALIDAR CONSENTIMIENTO DE TRATAMIENTO DE DATOS

        acepta_tratamiento = request.POST.get("acepta_tratamiento")

        if acepta_tratamiento != "1":
            return render(
                request,
                "login.html",
                {
                    "error_registro": (
                        "Debes aceptar la política de tratamiento "
                        "de datos personales para registrarte."
                    )
                },
            )

        # VALIDAR Y GUARDAR USUARIO

        try:

            if Usuario.objects.filter(email=email).exists():
                return render(
                    request,
                    "login.html",
                    {
                        "error_registro": (
                            "El correo ya está registrado."
                        )
                    },
                )

            if Usuario.objects.filter(
                nombre_usuario=nombre_usuario
            ).exists():
                return render(
                    request,
                    "login.html",
                    {
                        "error_registro": (
                            "El nombre de usuario ya está registrado."
                        )
                    },
                )

        # CREAR USUARIO Y CONSENTIMIENTO ATOMICAMENTE

            with transaction.atomic():

                usuario = Usuario.objects.create(
                    nombres=nombres,
                    apellidos=apellidos,
                    numero_tel=numero_tel,
                    nombre_usuario=nombre_usuario,
                    email=email,
                    fecha_nacimiento=fecha_nacimiento,
                    clave=make_password(clave),
                    id_rol_fk=ROL_USUARIO,
                )

                ConsentimientoTratamiento.objects.create(
                    id_usuario=usuario,
                    aceptado=True,
                    fecha_aceptacion=timezone.now(),
                    version_politica=VERSION_POLITICA_TRATAMIENTO,
                )

        except Exception:
            logger.exception(
                "Error inesperado durante el registro de un usuario."
            )

            return render(
                request,
                "login.html",
                {
                    "error_registro": (
                        "No fue posible completar el registro. "
                        "Inténtalo nuevamente."
                    )
                },
            )

        # REGISTRO CORRECTO

        return redirect("login")


# ==========================================
# LOGOUT
# ==========================================

class LogoutView(APIView):

    def get(self, request):

        logout(request)

        return redirect("login")

    def post(self, request):

        logout(request)

        return redirect("login")


# ==========================================
# PERFIL
# ==========================================

class PerfilView(APIView):

    permission_classes = [EsUsuarioAutenticado]

    def get(self, request, id_usuario=None):

        usuario_id = request.session.get("usuario_id")

        if not usuario_id:
            return redirect("login")

        # CONSULTAR UN PERFIL ESPECIFICO

        if id_usuario is not None:

            permiso_propietario = EsUsuarioPropietario()

            if not permiso_propietario.tiene_propiedad(
                request,
                id_usuario
            ):
                return Response(
                    {
                        "detail": (
                            "No tienes permisos para consultar "
                            "este perfil."
                        )
                    },
                    status=403
                )

            usuario = obtener_usuario(id_usuario)

            if usuario is None:
                return Response(
                    {"detail": "Usuario no encontrado."},
                    status=404
                )

            return Response({
                "id_usuario": usuario.id_usuario,
                "nombres": usuario.nombres,
                "apellidos": usuario.apellidos,
                "numero_tel": usuario.numero_tel,
                "nombre_usuario": usuario.nombre_usuario,
                "email": usuario.email,
                "fecha_nacimiento": usuario.fecha_nacimiento,
                "id_rol_fk": usuario.id_rol_fk,
            })

        # CONSULTAR PERFIL PROPIO

        usuario = obtener_usuario(usuario_id)

        if usuario is None:
            return redirect("login")

        return render(
            request,
            "perfil.html",
            {"usuario": usuario}
        )

    def post(self, request, id_usuario=None):

        usuario_id = request.session.get("usuario_id")

        if not usuario_id:
            return redirect("login")

        # IMPEDIR MODIFICACIONES DE PERFILES AJENOS

        if id_usuario is not None and id_usuario != usuario_id:
            return Response(
                {"detail": "No tienes permisos para modificar este perfil."},
                status=403
            )


        usuario = obtener_usuario(usuario_id)

        if usuario is None:
            return redirect("login")

        nombres = request.POST.get("nombres", "").strip()
        apellidos = request.POST.get("apellidos", "").strip()
        numero_tel = request.POST.get("numero_tel", "").strip()
        nombre_usuario = request.POST.get("nombre_usuario", "").strip()
        email = request.POST.get("email", "").strip()
        fecha_nacimiento = request.POST.get("fecha_nacimiento", "").strip()

        datos = {
            "nombres": nombres,
            "apellidos": apellidos,
            "numero_tel": numero_tel,
            "nombre_usuario": nombre_usuario,
            "email": email,
            "fecha_nacimiento": fecha_nacimiento,
        }

        def respuesta_error(mensaje):
            return render(
                request,
                "perfil.html",
                {
                    "usuario": usuario,
                    "datos_formulario": datos,
                    "error": mensaje,
                }
            )

        # VALIDAR CAMPOS OBLIGATORIOS

        if not all(datos.values()):
            return respuesta_error(
                "Todos los campos son obligatorios."
            )

        # VALIDAR NOMBRES

        patron_nombres = r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s'-]{2,100}"

        if not re.fullmatch(patron_nombres, nombres):
            return respuesta_error("Ingresa nombres válidos.")

        if not re.fullmatch(patron_nombres, apellidos):
            return respuesta_error("Ingresa apellidos válidos.")

        # VALIDAR TELEFONO

        if not re.fullmatch(r"[+0-9()\s-]{7,20}", numero_tel):
            return respuesta_error("Ingresa un teléfono válido.")

        # VALIDAR NOMBRE DE USUARIO

        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", nombre_usuario):
            return respuesta_error(
                "El nombre de usuario debe tener entre 3 y 50 caracteres "
                "y solo puede contener letras, números, puntos, guiones "
                "y guiones bajos."
            )


        # VALIDAR CORREO

        try:
            validate_email(email)

        except ValidationError:
            return respuesta_error(
                "Ingresa un correo electrónico válido."
            )

        # VALIDAR FECHA DE NACIMIENTO

        try:
            fecha_nacimiento_valida = date.fromisoformat(
                fecha_nacimiento
            )

        except ValueError:
            return respuesta_error("Ingresa una fecha válida.")

        if fecha_nacimiento_valida > date.today():
            return respuesta_error(
                "La fecha de nacimiento no puede ser futura."
            )

        # COMPROBAR CORREO DUPLICADO

        if Usuario.objects.filter(email=email).exclude(
            id_usuario=usuario_id
        ).exists():
            return respuesta_error(
                "El correo electrónico ya está registrado."
            )

        # COMPROBAR NOMBRE DE USUARIO DUPLICADO

        if Usuario.objects.filter(
            nombre_usuario=nombre_usuario
        ).exclude(id_usuario=usuario_id).exists():
            return respuesta_error(
                "El nombre de usuario ya está registrado."
            )

        # ACTUALIZAR CAMPOS PERMITIDOS

        try:
            usuario.nombres = nombres
            usuario.apellidos = apellidos
            usuario.numero_tel = numero_tel
            usuario.nombre_usuario = nombre_usuario
            usuario.email = email
            usuario.fecha_nacimiento = fecha_nacimiento_valida

            usuario.save(update_fields=[
                "nombres",
                "apellidos",
                "numero_tel",
                "nombre_usuario",
                "email",
                "fecha_nacimiento",
            ])

            # ACTUALIZAR SESION

            request.session["usuario_nombre"] = nombre_usuario
            request.session["usuario_email"] = email

            return render(
                request,
                "perfil.html",
                {
                    "usuario": usuario,
                    "mensaje": "Tus datos se actualizaron correctamente."
                }
            )

        except Exception:
            logger.exception(
                "Error al actualizar el perfil del usuario."
            )

            return respuesta_error(
                "No fue posible actualizar tus datos. Inténtalo nuevamente."
            )
