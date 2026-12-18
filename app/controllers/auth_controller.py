from typing import Dict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.auth_schema import LoginRequest, LoginResponse
from app.schemas.usuario_schema import UsuarioResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["3. Autenticación y Sesión (RF-01.03, RNF-02)"])


@router.post(
    "/login",
    response_model=ResponseRest[LoginResponse],
    summary="Iniciar sesión (bloqueo al 3er intento fallido y JWT de 15 min)",
)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    return ResponseRest.ok(AuthService(db).login(request))


@router.get(
    "/me",
    response_model=ResponseRest[UsuarioResponse],
    summary="Consultar sesión actual y permisos del usuario autenticado",
)
def perfil_actual(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok(AuthService(db).obtener_perfil_actual(current_user.username))


@router.post(
    "/logout",
    response_model=ResponseRest[Dict[str, str]],
    summary="Cerrar sesión y revocar el token activo",
)
def logout(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    AuthService(db).logout(current_user)
    return ResponseRest.ok({"mensaje": "Sesión cerrada correctamente"})
