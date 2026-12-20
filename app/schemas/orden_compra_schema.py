from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class DetalleOrdenCompraRequest(BaseModel):
    id_producto: int = Field(..., gt=0, examples=[1], description="ID del producto solicitado")
    cantidad_solicitada: int = Field(..., gt=0, examples=[10], description="Cantidad mayor a cero")
    precio_costo: Optional[Decimal] = Field(
        default=None,
        gt=Decimal("0.00"),
        examples=["1.25"],
        description="Costo unitario; si se omite usa el costo de referencia del proveedor o del producto",
    )


class OrdenCompraCreateRequest(BaseModel):
    id_proveedor: int = Field(..., gt=0, examples=[1], description="ID del proveedor activo")
    detalles: List[DetalleOrdenCompraRequest] = Field(
        ...,
        min_length=1,
        description="Líneas de detalle de la orden de compra (mínimo 1 producto)",
    )


class OrdenCompraEstadoRequest(BaseModel):
    estado: str = Field(
        ...,
        examples=["Enviada"],
        description=(
            "Nuevo estado permitido según máquina de estados: "
            "Pendiente, Enviada, Recibida parcialmente, Recibida totalmente, Anulada"
        ),
    )
    observacion: Optional[str] = Field(
        default=None,
        max_length=250,
        examples=["Orden enviada por correo al proveedor"],
    )


class DetalleOrdenCompraResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_detalle_oc: int
    id_producto: int
    producto_sku: Optional[str] = None
    producto_nombre: Optional[str] = None
    cantidad_solicitada: int
    precio_costo: Decimal
    iva_tarifa: Decimal
    subtotal_linea: Decimal
    iva_linea: Decimal
    total_linea: Decimal


class OrdenCompraResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_orden: int
    id_proveedor: int
    proveedor_razon_social: Optional[str] = None
    id_usuario: int
    secuencial: str
    estado: str
    fecha_emision: datetime
    subtotal: Decimal
    subtotal_iva_general: Decimal
    subtotal_iva_cero: Decimal
    iva_total: Decimal
    total: Decimal
    detalles: List[DetalleOrdenCompraResponse]
