from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Dict
import uuid

import bcrypt
import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config.settings import settings
from app.exceptions.app_exceptions import ForbiddenException, UnauthorizedException

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(plain_password: str) -> str:
    """Encripta la contraseña utilizando BCrypt (RNF-02)."""
    salt = bcrypt.gensalt(rounds=10)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verifica la contraseña en texto plano contra el hash BCrypt almacenado."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


class SessionActivityService:
    """Controla la expiración por inactividad a los 15 minutos y revocación en logout (RF-01.03, RNF-02)."""

    def __init__(self, timeout_minutes: int) -> None:
        self._sessions: Dict[str, datetime] = {}
        self._timeout = timedelta(minutes=timeout_minutes)

    def registrar_sesion(self, jti: str) -> None:
        self._sessions[jti] = datetime.now(timezone.utc)

    def validar_y_actualizar(self, jti: str) -> bool:
        ultima = self._sessions.get(jti)
        if ultima is None:
            return False
        ahora = datetime.now(timezone.utc)
        if ahora - ultima >= self._timeout:
            self._sessions.pop(jti, None)
            return False
        self._sessions[jti] = ahora
        return True

    def revocar_sesion(self, jti: str) -> None:
        self._sessions.pop(jti, None)


session_activity_service = SessionActivityService(settings.jwt_expiration_minutes)


def crear_token_jwt(id_usuario: int, username: str, nombre_rol: str) -> tuple[str, str, datetime]:
    ahora = datetime.now(timezone.utc)
    expira_en = ahora + timedelta(minutes=settings.jwt_expiration_minutes)
    jti = str(uuid.uuid4())
    payload = {
        "jti": jti,
        "sub": username,
        "id_usuario": id_usuario,
        "rol": nombre_rol,
        "iat": ahora,
        "exp": expira_en,
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, jti, expira_en


@dataclass
class CurrentUser:
    id_usuario: int
    username: str
    rol: str
    jti: str


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedException(
            "Debe autenticarse con un token Bearer válido para acceder a este recurso",
            "authorization",
        )

    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError:
        raise UnauthorizedException(
            "La sesión ha expirado tras 15 minutos. Por favor inicie sesión nuevamente.",
            "authorization",
        )
    except jwt.InvalidTokenError:
        raise UnauthorizedException("Token de autenticación inválido.", "authorization")

    jti = payload.get("jti")
    if not jti or not session_activity_service.validar_y_actualizar(jti):
        raise UnauthorizedException(
            "La sesión ha expirado por inactividad (15 minutos) o fue cerrada. Inicie sesión nuevamente.",
            "authorization",
        )

    return CurrentUser(
        id_usuario=int(payload["id_usuario"]),
        username=str(payload["sub"]),
        rol=str(payload["rol"]),
        jti=str(jti),
    )


def require_admin(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if current_user.rol.strip().lower() != "administrador":
        raise ForbiddenException(
            "No cuenta con permisos de Administrador para realizar esta operación",
            "autorizacion",
        )
    return current_user
