from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class VentaReporteItem(BaseModel):
    id_venta: int
    num_ticket: str
    id_turno: int
    id_cliente: int
    subtotal: Decimal
    descuento: Decimal
    iva_total: Decimal
    total: Decimal
    fecha_hora: datetime | None = None


class MedioPagoResumen(BaseModel):
    medio_pago: str
    total_recaudado: Decimal
    cantidad_pagos: int


class ReporteVentasResponse(BaseModel):
    total_ventas: int
    monto_subtotal: Decimal
    monto_descuento: Decimal
    monto_iva: Decimal
    monto_total: Decimal
    desglose_pagos: list[MedioPagoResumen]
    ventas: list[VentaReporteItem]


class CierreCajaReporteItem(BaseModel):
    id_turno: int
    num_cierre: str | None = None
    id_usuario: int
    terminal_pos: str
    base_inicial: Decimal
    saldo_esperado: Decimal
    saldo_declarado: Decimal | None = None
    diferencia: Decimal | None = None
    tipo_resultado: str | None = None
    fecha_apertura: datetime
    fecha_cierre: datetime | None = None


class ReporteCierresResponse(BaseModel):
    total_cierres: int
    suma_esperado: Decimal
    suma_declarado: Decimal
    suma_diferencias: Decimal
    cierres: list[CierreCajaReporteItem]


class RankingClienteItem(BaseModel):
    posicion: int
    id_cliente: int
    identificacion: str
    nombres: str
    cantidad_compras: int
    monto_total: Decimal


class InventarioReporteItem(BaseModel):
    id_producto: int
    sku: str | None = None
    nombre: str
    stock_actual: int
    pvp: Decimal
    activo: bool


class ReporteInventarioResponse(BaseModel):
    modulo_integrado: bool
    total_productos: int
    productos_bajo_stock: int
    items: list[InventarioReporteItem]