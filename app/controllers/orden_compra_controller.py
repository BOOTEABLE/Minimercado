from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.orden_compra_schema import OrdenCompraCreateRequest, OrdenCompraResponse
from app.services.orden_compra_service import OrdenCompraService

router = APIRouter(
    prefix="/api/ordenes-compra",
    tags=["8. Órdenes de Compra (RF-02.05 al RF-02.07)"],
)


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
