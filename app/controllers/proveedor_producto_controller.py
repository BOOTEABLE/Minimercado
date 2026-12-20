from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.proveedor_producto_schema import (
    HistorialCostoProveedorResponse,
    ProveedorProductoRequest,
    ProveedorProductoResponse,
    ProveedorProductoUpdateRequest,
)
from app.services.proveedor_producto_service import ProveedorProductoService

router = APIRouter(
    prefix="/api/proveedores",
    tags=["7. Productos por Proveedor e Historial de Costos (RF-02.04, RF-02.08)"],
)


@router.get(
    "/{id_proveedor}/productos",
    response_model=ResponseRest[ProveedorProductoResponse],
    summary="Listar productos asociados a un proveedor",
)
def listar_productos_proveedor(
    id_proveedor: int,
    solo_activos: bool = Query(default=False, description="Si es true, filtra únicamente asociaciones activas"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    items = ProveedorProductoService(db).listar_por_proveedor(id_proveedor, solo_activos=solo_activos)
    return ResponseRest.ok_list(items)


@router.post(
    "/{id_proveedor}/productos",
    response_model=ResponseRest[ProveedorProductoResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Asociar producto a proveedor con costo de referencia y plazo de entrega (RF-02.04)",
)
def asociar_producto_proveedor(
    id_proveedor: int,
    request: ProveedorProductoRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    creado = ProveedorProductoService(db).asociar(id_proveedor, request, current_user.id_usuario)
    return ResponseRest.ok(creado)


@router.put(
    "/{id_proveedor}/productos/{id_producto}",
    response_model=ResponseRest[ProveedorProductoResponse],
    summary="Actualizar costo de referencia / plazo de entrega (registra evolución histórica)",
)
def actualizar_producto_proveedor(
    id_proveedor: int,
    id_producto: int,
    request: ProveedorProductoUpdateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    actualizado = ProveedorProductoService(db).actualizar(id_proveedor, id_producto, request, current_user.id_usuario)
    return ResponseRest.ok(actualizado)


@router.get(
    "/{id_proveedor}/productos/{id_producto}/historial-costos",
    response_model=ResponseRest[HistorialCostoProveedorResponse],
    summary="Consultar evolución histórica de costos unitarios por proveedor y producto (RF-02.08)",
)
def historial_costos_proveedor_producto(
    id_proveedor: int,
    id_producto: int,
    desde: Optional[datetime] = Query(default=None, description="Fecha inicial ISO-8601"),
    hasta: Optional[datetime] = Query(default=None, description="Fecha final ISO-8601"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    historial = ProveedorProductoService(db).consultar_historial_costos(
        id_proveedor=id_proveedor,
        id_producto=id_producto,
        desde=desde,
        hasta=hasta,
    )
    return ResponseRest.ok_list([HistorialCostoProveedorResponse.model_validate(h) for h in historial])


@router.get(
    "/productos/{id_producto}/historial-costos",
    response_model=ResponseRest[HistorialCostoProveedorResponse],
    summary="Consultar evolución histórica de costos de un producto entre proveedores (RF-02.08)",
)
def historial_costos_producto(
    id_producto: int,
    id_proveedor: Optional[int] = Query(default=None, description="Filtra opcionalmente por proveedor"),
    desde: Optional[datetime] = Query(default=None, description="Fecha inicial ISO-8601"),
    hasta: Optional[datetime] = Query(default=None, description="Fecha final ISO-8601"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    historial = ProveedorProductoService(db).consultar_historial_por_producto(
        id_producto=id_producto,
        id_proveedor=id_proveedor,
        desde=desde,
        hasta=hasta,
    )
    return ResponseRest.ok_list([HistorialCostoProveedorResponse.model_validate(h) for h in historial])
