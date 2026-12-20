from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.recepcion_compra_schema import (
    MovimientoKardexResponse,
    RecepcionCompraCreateRequest,
    RecepcionCompraResponse,
)
from app.services.recepcion_compra_service import RecepcionCompraService

router = APIRouter(
    prefix="/api/recepciones-compra",
    tags=["9. Recepción de Mercancía y Kardex (RF-03.07, RF-03.08)"],
)


@router.get(
    "",
    response_model=ResponseRest[RecepcionCompraResponse],
    summary="Listar recepciones de compra (filtrable por orden)",
)
def listar_recepciones(
    id_orden: Optional[int] = Query(default=None, description="Filtra por ID de orden de compra"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    recepciones = RecepcionCompraService(db).listar(id_orden=id_orden)
    return ResponseRest.ok_list(recepciones)


@router.get(
    "/orden/{id_orden}",
    response_model=ResponseRest[RecepcionCompraResponse],
    summary="Listar recepciones asociadas a una orden de compra",
)
def listar_recepciones_por_orden(
    id_orden: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    recepciones = RecepcionCompraService(db).listar(id_orden=id_orden)
    return ResponseRest.ok_list(recepciones)


@router.get(
    "/kardex/{id_producto}",
    response_model=ResponseRest[MovimientoKardexResponse],
    summary="Consultar movimientos Kardex registrados para un producto",
)
def listar_kardex_producto(
    id_producto: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    movs = RecepcionCompraService(db).listar_kardex_producto(id_producto)
    return ResponseRest.ok_list(movs)


@router.get(
    "/{id_recepcion}",
    response_model=ResponseRest[RecepcionCompraResponse],
    summary="Obtener detalle de una recepción de compra por ID",
)
def obtener_recepcion(
    id_recepcion: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    recepcion = RecepcionCompraService(db).obtener_por_id(id_recepcion)
    return ResponseRest.ok(recepcion)


@router.post(
    "",
    response_model=ResponseRest[RecepcionCompraResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Registrar recepción parcial o total con lote, factura, caducidad, discrepancias y Kardex (RF-03.07, RF-03.08)",
)
def registrar_recepcion(
    request: RecepcionCompraCreateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    creada = RecepcionCompraService(db).registrar(request, current_user.id_usuario)
    return ResponseRest.ok(creada)
