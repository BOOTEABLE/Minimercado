from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class DetalleRecepcionRequest(BaseModel):
    id_producto: int = Field(..., gt=0, examples=[1], description="ID del producto perteneciente a la orden")
    lote: str = Field(..., min_length=1, max_length=50, examples=["LOT-2026-001"], description="Código de lote")
    fecha_caducidad: Optional[date] = Field(
        default=None,
        examples=["2027-06-30"],
        description="Fecha de caducidad del lote (opcional para no perecibles)",
    )
    cantidad_recibida: int = Field(..., ge=0, examples=[10], description="Cantidad física recibida")
    tipo_discrepancia: Optional[str] = Field(
        default=None,
        examples=["Faltante"],
        description="Discrepancia opcional: 'Faltante', 'Sobrante' o 'Producto dañado'",
    )
    cantidad_discrepancia: Optional[int] = Field(
        default=None,
        ge=0,
        examples=[2],
        description="Unidades afectadas por la discrepancia (obligatorio > 0 para 'Producto dañado')",
    )
    observacion_discrepancia: Optional[str] = Field(
        default=None,
        max_length=200,
        examples=["2 envases golpeados en transporte"],
    )


class RecepcionCompraCreateRequest(BaseModel):
    id_orden: int = Field(..., gt=0, examples=[1], description="ID de la orden de compra a recibir")
    numero_factura: str = Field(
        ...,
        min_length=1,
        max_length=50,
        examples=["001-002-000045678"],
        description="Número de factura del proveedor",
    )
    observaciones: Optional[str] = Field(
        default=None,
        max_length=250,
        examples=["Entrega parcial en bodega principal"],
    )
    detalles: List[DetalleRecepcionRequest] = Field(
        ...,
        min_length=1,
        description="Productos recibidos en esta entrega",
    )


class DetalleRecepcionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_detalle_recepcion: int
    id_producto: int
    producto_sku: Optional[str] = None
    producto_nombre: Optional[str] = None
    lote: str
    fecha_caducidad: Optional[date] = None
    cantidad_esperada: int
    cantidad_recibida: int
    cantidad_ingresada_stock: int
    precio_costo: Decimal
    tipo_discrepancia: Optional[str] = None
    cantidad_discrepancia: int
    observacion_discrepancia: Optional[str] = None


class RecepcionCompraResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_recepcion: int
    id_orden: int
    orden_secuencial: Optional[str] = None
    estado_orden_actualizado: Optional[str] = None
    id_usuario: int
    numero_factura: str
    observaciones: Optional[str] = None
    fecha_recepcion: datetime
    detalles: List[DetalleRecepcionResponse]


class MovimientoKardexResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_movimiento: int
    id_producto: int
    id_usuario: int
    tipo: str
    cantidad: int
    saldo_anterior: int
    saldo_resultante: int
    motivo: Optional[str] = None
    fecha_hora: datetime
