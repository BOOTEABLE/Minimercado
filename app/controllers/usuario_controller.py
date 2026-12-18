from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, require_admin
from app.response.response_rest import ResponseRest
from app.schemas.usuario_schema import UsuarioCreateRequest, UsuarioResponse, UsuarioUpdateRequest
from app.services.usuario_service import UsuarioService

router = APIRouter(prefix="/api/usuarios", tags=["2. Usuarios (RF-01.02, RNF-02)"])


@router.get("", response_model=ResponseRest[UsuarioResponse], summary="Listar usuarios")
def listar_usuarios(
    solo_activos: bool = Query(default=False, description="Si es true, devuelve únicamente usuarios activos"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return ResponseRest.ok_list(UsuarioService(db).listar_todos(solo_activos))


@router.get("/{id_usuario}", response_model=ResponseRest[UsuarioResponse], summary="Obtener usuario por ID")
def obtener_usuario(
    id_usuario: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    return ResponseRest.ok(UsuarioService(db).obtener_por_id(id_usuario))


@router.post(
    "",
    response_model=ResponseRest[UsuarioResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Registrar usuario (valida cédula 10 dígitos y cifra contraseña con BCrypt)",
)
def registrar_usuario(
    request: UsuarioCreateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_admin),
):
    return ResponseRest.ok(UsuarioService(db).registrar(request, current_user.id_usuario))


@router.put("/{id_usuario}", response_model=ResponseRest[UsuarioResponse], summary="Editar usuario")
def editar_usuario(
    id_usuario: int,
    request: UsuarioUpdateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_admin),
):
    return ResponseRest.ok(UsuarioService(db).editar(id_usuario, request, current_user.id_usuario))


@router.patch("/{id_usuario}/estado", response_model=ResponseRest[UsuarioResponse], summary="Activar o inactivar usuario")
def cambiar_estado_usuario(
    id_usuario: int,
    estado: bool = Query(..., description="true = Activo, false = Inactivo"),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_admin),
):
    return ResponseRest.ok(UsuarioService(db).cambiar_estado(id_usuario, estado, current_user.id_usuario))


@router.patch(
    "/{id_usuario}/desbloquear",
    response_model=ResponseRest[UsuarioResponse],
    summary="Desbloquear cuenta bloqueada por intentos fallidos",
)
def desbloquear_usuario(
    id_usuario: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_admin),
):
    return ResponseRest.ok(UsuarioService(db).desbloquear_cuenta(id_usuario, current_user.id_usuario))
