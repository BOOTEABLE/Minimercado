from sqlalchemy.orm import Session

from app.config.security import (
    CurrentUser,
    crear_token_jwt,
    session_activity_service,
    verify_password,
)
from app.config.settings import settings
from app.exceptions.app_exceptions import ResourceNotFoundException, UnauthorizedException
from app.repositories.usuario_repository import UsuarioRepository
from app.schemas.auth_schema import LoginRequest, LoginResponse
from app.schemas.usuario_schema import UsuarioResponse
from app.services.auditoria_service import AuditoriaService


class AuthService:
    """Servicio de autenticación y control de sesión (RF-01.03, RNF-02)."""

    def __init__(self, db: Session) -> None:
        self.usuario_repository = UsuarioRepository(db)
        self.auditoria = AuditoriaService(db)

    def login(self, request: LoginRequest) -> LoginResponse:
        username = request.username.strip()
        usuario = self.usuario_repository.find_by_username_ignore_case(username)

        if not usuario:
            self.auditoria.registrar_evento(
                None,
                "SEGURIDAD",
                "LOGIN_FALLIDO",
                f"Intento de inicio de sesión con usuario inexistente: '{username}'",
            )
            raise UnauthorizedException("Usuario o contraseña incorrectos", "credenciales")

        if not usuario.estado:
            self.auditoria.registrar_evento(
                usuario.id_usuario,
                "SEGURIDAD",
                "LOGIN_RECHAZADO",
                f"Intento de acceso con cuenta inactiva: '{usuario.username}'",
            )
            raise UnauthorizedException("La cuenta se encuentra inactiva. Contacte al Administrador.", "estado")

        if usuario.bloqueado:
            self.auditoria.registrar_evento(
                usuario.id_usuario,
                "SEGURIDAD",
                "LOGIN_BLOQUEADO",
                f"Intento de acceso sobre cuenta bloqueada: '{usuario.username}'",
            )
            raise UnauthorizedException(
                f"Cuenta bloqueada automáticamente tras {settings.max_login_attempts} intentos fallidos consecutivos. "
                "Solicite desbloqueo al Administrador.",
                "bloqueado",
            )

        if not usuario.rol or not usuario.rol.activo:
            raise UnauthorizedException("El perfil asignado a esta cuenta se encuentra inactivo.", "rol")

        if not verify_password(request.password, usuario.password_hash):
            usuario.incrementar_intentos_fallidos(settings.max_login_attempts)
            self.usuario_repository.save(usuario)

            if usuario.bloqueado:
                self.auditoria.registrar_evento(
                    usuario.id_usuario,
                    "SEGURIDAD",
                    "BLOQUEO_AUTOMATICO",
                    f"Cuenta '{usuario.username}' bloqueada tras alcanzar {settings.max_login_attempts} intentos fallidos",
                )
                raise UnauthorizedException(
                    f"Contraseña incorrecta. La cuenta ha sido bloqueada automáticamente tras "
                    f"{settings.max_login_attempts} intentos fallidos consecutivos.",
                    "password",
                )

            restantes = settings.max_login_attempts - usuario.intentos_fallidos
            self.auditoria.registrar_evento(
                usuario.id_usuario,
                "SEGURIDAD",
                "LOGIN_FALLIDO",
                f"Contraseña incorrecta para '{usuario.username}' "
                f"(intento {usuario.intentos_fallidos}/{settings.max_login_attempts})",
            )
            raise UnauthorizedException(
                f"Usuario o contraseña incorrectos. Intentos restantes antes del bloqueo: {restantes}",
                "password",
            )

        usuario.reiniciar_intentos_fallidos()
        self.usuario_repository.save(usuario)

        token, jti, expira_en = crear_token_jwt(usuario.id_usuario, usuario.username, usuario.rol.nombre)
        session_activity_service.registrar_sesion(jti)

        self.auditoria.registrar_evento(
            usuario.id_usuario,
            "SEGURIDAD",
            "LOGIN_EXITOSO",
            f"Inicio de sesión exitoso para '{usuario.username}' (rol: {usuario.rol.nombre})",
        )

        return LoginResponse(
            token=token,
            tipo="Bearer",
            expira_en_minutos=settings.jwt_expiration_minutes,
            expira_en=expira_en,
            usuario=UsuarioResponse.from_entity(usuario),
        )

    def obtener_perfil_actual(self, username: str) -> UsuarioResponse:
        usuario = self.usuario_repository.find_by_username_ignore_case(username)
        if not usuario:
            raise ResourceNotFoundException("Usuario autenticado no encontrado", "username")
        return UsuarioResponse.from_entity(usuario)

    def logout(self, current_user: CurrentUser) -> None:
        session_activity_service.revocar_sesion(current_user.jti)
        self.auditoria.registrar_evento(
            current_user.id_usuario,
            "SEGURIDAD",
            "LOGOUT",
            f"Cierre de sesión voluntario para '{current_user.username}'",
        )
