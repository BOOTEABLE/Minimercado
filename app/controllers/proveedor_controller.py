from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.proveedor_schema import ProveedorRequest, ProveedorResponse, ProveedorUpdateRequest
from app.services.proveedor_service import ProveedorService

router = APIRouter(prefix="/api/proveedores", tags=["6. Proveedores (RF-02.01 al RF-02.03)"])


@router.get("", response_model=ResponseRest[ProveedorResponse], summary="Listar proveedores")
def listar_proveedores(
    solo_activos: bool = Query(default=False, description="Si es true, devuelve únicamente proveedores activos"),
    buscar: Optional[str] = Query(default=None, description="Filtra por RUC o razón social"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    proveedores = ProveedorService(db).listar(solo_activos=solo_activos, buscar=buscar)
    return ResponseRest.ok_list([ProveedorResponse.model_validate(p) for p in proveedores])


@router.get("/{id_proveedor}", response_model=ResponseRest[ProveedorResponse], summary="Obtener proveedor por ID")
def obtener_proveedor(
    id_proveedor: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    proveedor = ProveedorService(db).obtener_por_id(id_proveedor)
    return ResponseRest.ok(ProveedorResponse.model_validate(proveedor))


@router.post(
    "",
    response_model=ResponseRest[ProveedorResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Registrar proveedor (valida RUC de 13 dígitos y unicidad)",
)
def crear_proveedor(
    request: ProveedorRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    creado = ProveedorService(db).crear(request, current_user.id_usuario)
    return ResponseRest.ok(ProveedorResponse.model_validate(creado))


@router.put("/{id_proveedor}", response_model=ResponseRest[ProveedorResponse], summary="Actualizar proveedor")
def actualizar_proveedor(
    id_proveedor: int,
    request: ProveedorUpdateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    actualizado = ProveedorService(db).actualizar(id_proveedor, request, current_user.id_usuario)
    return ResponseRest.ok(ProveedorResponse.model_validate(actualizado))


@router.patch(
    "/{id_proveedor}/estado",
    response_model=ResponseRest[ProveedorResponse],
    summary="Activar o inactivar proveedor lógicamente",
)
def cambiar_estado_proveedor(
    id_proveedor: int,
    activo: bool = Query(..., description="true = Activo, false = Inactivo"),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    actualizado = ProveedorService(db).cambiar_estado(id_proveedor, activo, current_user.id_usuario)
    return ResponseRest.ok(ProveedorResponse.model_validate(actualizado))


@router.delete(
    "/{id_proveedor}",
    response_model=ResponseRest[ProveedorResponse],
    summary="Inactivar lógicamente un proveedor (RF-02.03)",
)
def inactivar_proveedor(
    id_proveedor: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    inactivado = ProveedorService(db).inactivar(id_proveedor, current_user.id_usuario)
    return ResponseRest.ok(ProveedorResponse.model_validate(inactivado))
