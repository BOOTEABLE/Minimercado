from datetime import date
from io import BytesIO

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.reporte_schema import (
    RankingClienteItem,
    ReporteCierresResponse,
    ReporteInventarioResponse,
    ReporteVentasResponse,
    VentaPorCategoriaItem,
    VentaPorProductoItem,
)
from app.services.reporte_service import ReporteService

router = APIRouter(prefix="/api/reportes", tags=["Reportes"])


@router.get("/ventas", response_model=ResponseRest[ReporteVentasResponse])
def obtener_reporte_ventas(
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    id_categoria: int | None = Query(default=None),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    data = ReporteService(db).reporte_ventas(fecha_desde, fecha_hasta, id_categoria=id_categoria)
    return ResponseRest.ok(data)


@router.get("/ventas/productos", response_model=ResponseRest[VentaPorProductoItem])
def obtener_reporte_ventas_por_producto(
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    id_categoria: int | None = Query(default=None),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    items = ReporteService(db).reporte_ventas_por_producto(fecha_desde, fecha_hasta, id_categoria=id_categoria)
    return ResponseRest.ok_list(items)


@router.get("/ventas/categorias", response_model=ResponseRest[VentaPorCategoriaItem])
def obtener_reporte_ventas_por_categoria(
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    items = ReporteService(db).reporte_ventas_por_categoria(fecha_desde, fecha_hasta)
    return ResponseRest.ok_list(items)


@router.get("/cierres", response_model=ResponseRest[ReporteCierresResponse])
def obtener_reporte_cierres(
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    data = ReporteService(db).reporte_cierres(fecha_desde, fecha_hasta)
    return ResponseRest.ok(data)


@router.get("/clientes/ranking", response_model=ResponseRest[RankingClienteItem])
def obtener_ranking_clientes(
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    limite: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    ranking = ReporteService(db).reporte_ranking_clientes(fecha_desde, fecha_hasta, limite)
    return ResponseRest.ok_list(ranking)


@router.get("/inventario", response_model=ResponseRest[ReporteInventarioResponse])
def obtener_reporte_inventario(
    solo_bajo_stock: bool = Query(default=False),
    umbral: int = Query(default=5, ge=0),
    id_categoria: int | None = Query(default=None),
    solo_activos: bool = Query(default=False),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    data = ReporteService(db).reporte_inventario(
        solo_bajo_stock=solo_bajo_stock,
        umbral=umbral,
        id_categoria=id_categoria,
        solo_activos=solo_activos,
    )
    return ResponseRest.ok(data)


@router.get("/{tipo}/exportar")
def exportar_reporte(
    tipo: str,
    formato: str = Query(..., description="pdf o xlsx"),
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    contenido, media_type, filename = ReporteService(db).exportar(
        tipo=tipo,
        formato=formato,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
    )
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return StreamingResponse(BytesIO(contenido), media_type=media_type, headers=headers)