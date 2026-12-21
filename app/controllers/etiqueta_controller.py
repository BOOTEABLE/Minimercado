from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.etiqueta_schema import CambioPrecioEtiquetaResponse, EtiquetasProductosRequest, EtiquetaPrecioResponse
from app.services.etiqueta_service import EtiquetaService


router = APIRouter(prefix="/api/etiquetas-precio", tags=["10. Inventario: Etiquetas e Historial de Precios (RF-03.10, RF-03.12)"])


@router.post("/productos", response_model=ResponseRest[EtiquetaPrecioResponse], summary="Preparar etiquetas individuales o por lista de productos")
def etiquetas_productos(
    request: EtiquetasProductosRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok_list(EtiquetaService(db).etiquetas_productos(request))


@router.get("/productos/{id_producto}", response_model=ResponseRest[EtiquetaPrecioResponse], summary="Preparar etiqueta individual de un producto")
def etiqueta_producto(
    id_producto: int,
    cantidad_etiquetas: int = Query(default=1, ge=1, le=500),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    request = EtiquetasProductosRequest(productos=[{"id_producto": id_producto, "cantidad_etiquetas": cantidad_etiquetas}])
    return ResponseRest.ok_list(EtiquetaService(db).etiquetas_productos(request))


@router.get("/recepciones/{id_recepcion}", response_model=ResponseRest[EtiquetaPrecioResponse], summary="Preparar etiquetas masivas por recepción y lote")
def etiquetas_recepcion(
    id_recepcion: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok_list(EtiquetaService(db).etiquetas_recepcion(id_recepcion))


@router.get("/cambios-precio", response_model=ResponseRest[CambioPrecioEtiquetaResponse], summary="Listar cambios de precio disponibles para reimpresión")
def cambios_precio(
    limite: int = Query(default=50, ge=1, le=200),
    solo_disponibles: bool = Query(default=True, description="Si es true, muestra cambios pendientes/disponibles para reimpresión"),
    id_producto: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok_list(EtiquetaService(db).cambios_precios(limite, solo_disponibles, id_producto))
