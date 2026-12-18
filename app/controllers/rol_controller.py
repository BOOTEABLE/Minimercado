from typing import Dict
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, require_admin
from app.response.response_rest import ResponseRest
from app.schemas.rol_schema import RolRequest, RolResponse
from app.services.rol_service import RolService

router = APIRouter(prefix="/api/roles", tags=["1. Roles y Perfiles (RF-01.01)"])


@router.get("", response_model=ResponseRest[RolResponse], summary="Listar roles")
def listar_roles(
    solo_activos: bool = Query(default=False, description="Si es true, filtra únicamente roles activos"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    roles = RolService(db).listar_todos(solo_activos)
    return ResponseRest.ok_list([RolResponse.model_validate(r) for r in roles])


@router.get("/{id_rol}", response_model=ResponseRest[RolResponse], summary="Obtener rol por ID")
def obtener_rol(
    id_rol: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    rol = RolService(db).obtener_por_id(id_rol)
    return ResponseRest.ok(RolResponse.model_validate(rol))


@router.post("", response_model=ResponseRest[RolResponse], status_code=status.HTTP_201_CREATED, summary="Crear rol")
def crear_rol(
    request: RolRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_admin),
):
    creado = RolService(db).crear(request, current_user.id_usuario)
    return ResponseRest.ok(RolResponse.model_validate(creado))


@router.put("/{id_rol}", response_model=ResponseRest[RolResponse], summary="Actualizar rol")
def actualizar_rol(
    id_rol: int,
    request: RolRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_admin),
):
    actualizado = RolService(db).actualizar(id_rol, request, current_user.id_usuario)
    return ResponseRest.ok(RolResponse.model_validate(actualizado))


@router.patch("/{id_rol}/permisos", response_model=ResponseRest[RolResponse], summary="Actualizar permisos por módulo")
def actualizar_permisos(
    id_rol: int,
    permisos: Dict[str, Dict[str, bool]],
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_admin),
):
    actualizado = RolService(db).actualizar_permisos(id_rol, permisos, current_user.id_usuario)
    return ResponseRest.ok(RolResponse.model_validate(actualizado))


@router.patch("/{id_rol}/estado", response_model=ResponseRest[RolResponse], summary="Activar o desactivar rol")
def cambiar_estado_rol(
    id_rol: int,
    activo: bool = Query(..., description="true = Activo, false = Inactivo"),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_admin),
):
    actualizado = RolService(db).cambiar_estado(id_rol, activo, current_user.id_usuario)
    return ResponseRest.ok(RolResponse.model_validate(actualizado))
