from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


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


class VentaPorProductoItem(BaseModel):
    id_producto: int
    sku: str
    producto: str
    id_categoria: int
    categoria: str
    unidades_vendidas: int
    total_vendido: Decimal


class VentaPorCategoriaItem(BaseModel):
    id_categoria: int
    categoria: str
    unidades_vendidas: int
    total_vendido: Decimal


class ReporteVentasResponse(BaseModel):
    total_ventas: int
    monto_subtotal: Decimal
    monto_descuento: Decimal
    monto_iva: Decimal
    monto_total: Decimal
    desglose_pagos: list[MedioPagoResumen]
    por_producto: list[VentaPorProductoItem] = Field(default_factory=list)
    por_categoria: list[VentaPorCategoriaItem] = Field(default_factory=list)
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
    id_categoria: int | None = None
    categoria: str | None = None
    stock_actual: int
    stock_minimo: int = 0
    bajo_stock: bool = False
    precio_costo: Decimal = Decimal("0.00")
    pvp: Decimal
    valor_total_costo: Decimal = Decimal("0.00")
    valor_total_pvp: Decimal = Decimal("0.00")
    activo: bool


class ReporteInventarioResponse(BaseModel):
    modulo_integrado: bool
    total_productos: int
    productos_bajo_stock: int
    total_unidades: int = 0
    valorizado_total_costo: Decimal = Decimal("0.00")
    valorizado_total_pvp: Decimal = Decimal("0.00")
    items: list[InventarioReporteItem]