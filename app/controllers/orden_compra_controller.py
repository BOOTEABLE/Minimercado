from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.orden_compra_schema import (
    OrdenCompraCreateRequest,
    OrdenCompraEstadoRequest,
    OrdenCompraResponse,
)
from app.services.orden_compra_service import OrdenCompraService

router = APIRouter(
    prefix="/api/ordenes-compra",
    tags=["8. Órdenes de Compra (RF-02.05 al RF-02.07)"],
)


@router.get(
    "",
    response_model=ResponseRest[OrdenCompraResponse],
    summary="Listar historial cronológico de órdenes de compra filtrable por proveedor, estado y fechas (RF-02.07)",
)
def listar_ordenes_compra(
    id_proveedor: Optional[int] = Query(default=None, description="Filtra por ID de proveedor"),
    estado: Optional[str] = Query(
        default=None,
        description="Filtra por estado (Pendiente, Enviada, Recibida parcialmente, Recibida totalmente, Anulada)",
    ),
    desde: Optional[datetime] = Query(default=None, description="Fecha inicial ISO-8601"),
    hasta: Optional[datetime] = Query(default=None, description="Fecha final ISO-8601"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    ordenes = OrdenCompraService(db).listar(
        id_proveedor=id_proveedor,
        estado=estado,
        desde=desde,
        hasta=hasta,
    )
    return ResponseRest.ok_list(ordenes)


@router.get(
    "/proveedor/{id_proveedor}",
    response_model=ResponseRest[OrdenCompraResponse],
    summary="Consultar historial cronológico de órdenes de compra de un proveedor (RF-02.07)",
)
def listar_ordenes_por_proveedor(
    id_proveedor: int,
    estado: Optional[str] = Query(default=None, description="Filtra por estado"),
    desde: Optional[datetime] = Query(default=None, description="Fecha inicial ISO-8601"),
    hasta: Optional[datetime] = Query(default=None, description="Fecha final ISO-8601"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    ordenes = OrdenCompraService(db).listar(
        id_proveedor=id_proveedor,
        estado=estado,
        desde=desde,
        hasta=hasta,
    )
    return ResponseRest.ok_list(ordenes)


@router.get(
    "/{id_orden}",
    response_model=ResponseRest[OrdenCompraResponse],
    summary="Obtener detalle de una orden de compra por ID",
)
def obtener_orden_compra(
    id_orden: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    orden = OrdenCompraService(db).obtener_por_id(id_orden)
    return ResponseRest.ok(orden)


@router.post(
    "",
    response_model=ResponseRest[OrdenCompraResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Crear orden de compra con secuencial automático y cálculo de subtotal, IVA (15%/0%) y total (RF-02.05)",
)
def crear_orden_compra(
    request: OrdenCompraCreateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    creada = OrdenCompraService(db).crear(request, current_user.id_usuario)
    return ResponseRest.ok(creada)


@router.patch(
    "/{id_orden}/estado",
    response_model=ResponseRest[OrdenCompraResponse],
    summary="Cambiar estado de orden de compra validando la máquina de estados (RF-02.06)",
)
def cambiar_estado_orden_compra(
    id_orden: int,
    request: OrdenCompraEstadoRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    actualizada = OrdenCompraService(db).cambiar_estado(id_orden, request, current_user.id_usuario)
    return ResponseRest.ok(actualizada)
