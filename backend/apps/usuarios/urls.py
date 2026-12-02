from django.urls import path

from .views import (
    LoginView,
    LogoutView,
    PerfilView,
    RegisterView,
    password_reset_request,
    password_reset_confirm,
)


urlpatterns = (

    # ==========================================
    # LOGIN
    # ==========================================

    path(
        "login/",
        LoginView.as_view(),
        name="login"
    ),

    # ==========================================
    # REGISTRO
    # ==========================================

    path(
        "register/",
        RegisterView.as_view(),
        name="register"
    ),

    # ==========================================
    # LOGOUT
    # ==========================================

    path(
        "logout/",
        LogoutView.as_view(),
        name="logout"
    ),


    # ==========================================
    # RECUPERACIÓN DE CONTRASEÑA
    # ==========================================

    path(
        "password-reset/",
        password_reset_request,
        name="password_reset_request",
    ),

    path(
        "password-reset/<str:token>/",
        password_reset_confirm,
        name="password_reset_confirm",
    ),

    # ==========================================
    # PERFIL
    # ==========================================

    path(
        "perfil/",
        PerfilView.as_view(),
        name="perfil_propio"
    ),

    path(
        "perfil/<int:id_usuario>/",
        PerfilView.as_view(),
        name="perfil_detalle"
    ),
)
