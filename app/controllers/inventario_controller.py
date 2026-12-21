from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.inventario_schema import AlertaInventarioResponse, StockProductoResponse, UbicacionProductoRequest, UbicacionProductoResponse
from app.services.inventario_service import InventarioService


router = APIRouter(prefix="/api/inventario", tags=["8. Inventario: Stock, Ubicaciones y Alertas (RF-03.01, RF-03.03, RF-03.09)"])


@router.get("/stock", response_model=ResponseRest[StockProductoResponse], summary="Consultar stock en tiempo real por categoría y estado")
def consultar_stock(
    id_categoria: Optional[int] = Query(default=None, gt=0, description="Filtra por categoría"),
    estado: Optional[str] = Query(default=None, description="Normal, Stock Bajo o Agotado"),
    solo_activos: bool = Query(default=True, description="Si es true, excluye productos inactivos"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    data = InventarioService(db).consultar_stock(id_categoria=id_categoria, estado=estado, solo_activos=solo_activos)
    return ResponseRest.ok_list(data)


@router.get("/ubicaciones", response_model=ResponseRest[UbicacionProductoResponse], summary="Consultar ubicación física y lotes por producto")
def consultar_ubicaciones(
    id_categoria: Optional[int] = Query(default=None, gt=0, description="Filtra por categoría"),
    id_producto: Optional[int] = Query(default=None, gt=0, description="Consulta un producto específico"),
    solo_activos: bool = Query(default=True, description="Si es true, excluye productos inactivos"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    data = InventarioService(db).consultar_ubicaciones(id_categoria=id_categoria, id_producto=id_producto, solo_activos=solo_activos)
    return ResponseRest.ok_list(data)


@router.patch("/productos/{id_producto}/ubicacion", response_model=ResponseRest[UbicacionProductoResponse], summary="Actualizar ubicación física de producto")
def actualizar_ubicacion(
    id_producto: int,
    request: UbicacionProductoRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    data = InventarioService(db).actualizar_ubicacion(id_producto, request.ubicacion, current_user.id_usuario)
    return ResponseRest.ok(data)


@router.get("/alertas", response_model=ResponseRest[AlertaInventarioResponse], summary="Consultar alertas de stock bajo, agotado y caducidad")
def consultar_alertas(
    id_categoria: Optional[int] = Query(default=None, gt=0, description="Filtra por categoría"),
    solo_activos: bool = Query(default=True, description="Si es true, excluye productos inactivos"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    data = InventarioService(db).consultar_alertas(id_categoria=id_categoria, solo_activos=solo_activos)
    return ResponseRest.ok_list(data)
