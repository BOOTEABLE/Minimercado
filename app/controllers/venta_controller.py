from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.exceptions.app_exceptions import BusinessException
from app.response.response_rest import ResponseRest
from app.schemas.venta_schema import BuscarProductoResponse, ConfirmarVentaRequest, VentaResponse
from app.services.adapters import CajaPortAdapter, ClientePortAdapter, PagoPortAdapter
from app.services.ventas.ports import CajaPort, ClientePort, InventarioPort, PagoPort
from app.services.ventas.ventas_service import VentasService

router = APIRouter(prefix="/api/ventas", tags=["Ventas POS"])


def get_inventario_port() -> InventarioPort:
    raise BusinessException("Adaptador de inventario de Persona 2 no integrado", "inventario")


def get_pago_port(db: Session = Depends(get_db)) -> PagoPort:
    return PagoPortAdapter(db)


def get_caja_port(db: Session = Depends(get_db)) -> CajaPort:
    return CajaPortAdapter(db)


def get_cliente_port(db: Session = Depends(get_db)) -> ClientePort:
    return ClientePortAdapter(db)


@router.get("/productos/buscar", response_model=ResponseRest[BuscarProductoResponse])
def buscar_producto(
    codigo: str | None = None,
    sku: str | None = None,
    nombre: str | None = None,
    inventario: InventarioPort = Depends(get_inventario_port),
    _: CurrentUser = Depends(get_current_user),
):
    if not any((codigo, sku, nombre)):
        raise BusinessException("Indique código, SKU o nombre", "filtro")
    productos = inventario.buscar_producto(codigo=codigo, sku=sku, nombre=nombre)
    encontrados = []
    for producto in productos:
        if not producto.activo or producto.stock_actual <= 0:
            continue
        if codigo and producto.codigo_barras != codigo:
            continue
        if sku and producto.sku != sku:
            continue
        if nombre and nombre.casefold() not in producto.nombre.casefold():
            continue
        encontrados.append(
            BuscarProductoResponse(
                id_producto=producto.id_producto,
                codigo_barras=producto.codigo_barras,
                sku=producto.sku,
                nombre=producto.nombre,
                pvp=producto.pvp,
                iva_tarifa=producto.iva_tarifa,
                stock=producto.stock_actual,
            )
        )
    return ResponseRest.ok_list(encontrados)


@router.post("/confirmar", response_model=ResponseRest[VentaResponse])
def confirmar_venta(
    request: ConfirmarVentaRequest,
    db: Session = Depends(get_db),
    inventario: InventarioPort = Depends(get_inventario_port),
    caja: CajaPort = Depends(get_caja_port),
    cliente_port: ClientePort = Depends(get_cliente_port),
    current_user: CurrentUser = Depends(get_current_user),
):
    if request.identificacion_cliente:
        cliente = cliente_port.obtener_o_consumidor_final(request.identificacion_cliente)
    elif request.id_cliente is not None:
        cliente = cliente_port.obtener_por_id(request.id_cliente)
    else:
        cliente = cliente_port.obtener_o_consumidor_final(None)

    venta = VentasService(db, inventario=inventario, caja=caja, cliente=cliente_port).confirmar_venta(
        current_user.id_usuario,
        [linea.model_dump() for linea in request.lineas],
        cliente.id_cliente,
        request.descuento_total.model_dump() if request.descuento_total else None,
        cliente,
    )
    return ResponseRest.ok(VentaResponse.model_validate(venta))


@router.get("/{id_venta}/comprobante", response_model=ResponseRest[dict])
def comprobante(
    id_venta: int,
    db: Session = Depends(get_db),
    pagos: PagoPort = Depends(get_pago_port),
    _: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok(VentasService(db).comprobante(id_venta, pagos.obtener_pagos_de_venta(id_venta)))
