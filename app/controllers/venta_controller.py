from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.exceptions.app_exceptions import BusinessException, ForbiddenException
from app.models.usuario import Usuario
from app.response.response_rest import ResponseRest
from app.schemas.venta_schema import AnularItemRequest, BuscarProductoResponse, CalcularCarritoRequest, ConfirmarVentaRequest, VentaResponse
from app.services.adapters import CajaPortAdapter, ClientePortAdapter, InventarioPortAdapter, PagoPortAdapter
from app.services.ventas.ports import CajaPort, ClientePort, InventarioPort, PagoPort
from app.services.ventas.ventas_service import VentasService

router = APIRouter(prefix="/api/ventas", tags=["Ventas POS"])


def _validar_permiso(db: Session, user: CurrentUser, accion: str) -> CurrentUser:
    usuario = db.get(Usuario, user.id_usuario)
    if not usuario or not usuario.rol or not usuario.rol.validar_acceso("ventas", accion):
        raise ForbiddenException("No cuenta con permisos para esta operación de ventas", "autorizacion")
    return user


def require_lectura(db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    return _validar_permiso(db, user, "lectura")


def require_creacion(db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    return _validar_permiso(db, user, "creacion")


def get_inventario_port(db: Session = Depends(get_db)) -> InventarioPort:
    return InventarioPortAdapter(db)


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
    _: CurrentUser = Depends(require_lectura),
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


@router.post("/carrito/calcular", response_model=ResponseRest[dict])
def calcular_carrito(request: CalcularCarritoRequest, db: Session = Depends(get_db), inventario: InventarioPort = Depends(get_inventario_port), _: CurrentUser = Depends(require_lectura)):
    resultado = VentasService(db, inventario=inventario).calcular_carrito(
        [linea.model_dump() for linea in request.lineas],
        request.descuento_total.model_dump() if request.descuento_total else None,
    )
    return ResponseRest.ok(resultado)


@router.post("/carrito/anular-item", response_model=ResponseRest[dict])
def anular_item(request: AnularItemRequest, db: Session = Depends(get_db), current_user: CurrentUser = Depends(require_creacion)):
    return ResponseRest.ok(VentasService(db).anular_item_en_proceso(current_user.id_usuario, request.id_producto, request.cantidad))


@router.post("/confirmar", response_model=ResponseRest[VentaResponse])
def confirmar_venta(
    request: ConfirmarVentaRequest,
    db: Session = Depends(get_db),
    inventario: InventarioPort = Depends(get_inventario_port),
    caja: CajaPort = Depends(get_caja_port),
    cliente_port: ClientePort = Depends(get_cliente_port),
    pago: PagoPort = Depends(get_pago_port),
    current_user: CurrentUser = Depends(require_creacion),
):
    if request.identificacion_cliente:
        cliente = cliente_port.obtener_o_consumidor_final(request.identificacion_cliente)
    elif request.id_cliente is not None:
        cliente = cliente_port.obtener_por_id(request.id_cliente)
    else:
        cliente = cliente_port.obtener_o_consumidor_final(None)

    venta = VentasService(db, inventario=inventario, caja=caja, cliente=cliente_port, pago=pago).confirmar_venta(
        current_user.id_usuario,
        [linea.model_dump() for linea in request.lineas],
        cliente.id_cliente,
        request.descuento_total.model_dump() if request.descuento_total else None,
        cliente,
        [p.model_dump() for p in request.pagos] if request.pagos is not None else None,
    )
    return ResponseRest.ok(VentaResponse.model_validate(venta))


@router.get("/{id_venta}/comprobante", response_model=ResponseRest[dict])
def comprobante(
    id_venta: int,
    db: Session = Depends(get_db),
    pagos: PagoPort = Depends(get_pago_port),
    _: CurrentUser = Depends(require_lectura),
):
    return ResponseRest.ok(VentasService(db).comprobante(id_venta, pagos.obtener_pagos_de_venta(id_venta)))
