from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class ProveedorProductoRequest(BaseModel):
    id_producto: int = Field(..., gt=0, examples=[1], description="ID del producto del catálogo")
    costo_referencia: Decimal = Field(
        ...,
        gt=Decimal("0.00"),
        examples=["1.25"],
        description="Costo unitario de referencia pactado con el proveedor",
    )
    plazo_entrega_dias: int = Field(
        ...,
        ge=0,
        examples=[3],
        description="Plazo estimado de entrega en días",
    )
    activo: bool = Field(default=True)
    observacion: Optional[str] = Field(
        default=None,
        max_length=200,
        examples=["Lista de precios inicial"],
        description="Observación opcional para el registro histórico de costos",
    )


class ProveedorProductoUpdateRequest(BaseModel):
    costo_referencia: Decimal = Field(..., gt=Decimal("0.00"), examples=["1.35"])
    plazo_entrega_dias: int = Field(..., ge=0, examples=[5])
    activo: bool = Field(default=True)
    observacion: Optional[str] = Field(
        default=None,
        max_length=200,
        examples=["Ajuste trimestral del proveedor"],
    )


class ProveedorProductoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_proveedor_producto: int
    id_proveedor: int
    id_producto: int
    producto_sku: Optional[str] = None
    producto_nombre: Optional[str] = None
    costo_referencia: Decimal
    plazo_entrega_dias: int
    activo: bool
    actualizado_en: datetime


class HistorialCostoProveedorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_historial_costo: int
    id_proveedor: int
    id_producto: int
    costo_unitario: Decimal
    fecha_registro: datetime
    id_usuario: Optional[int] = None
    observacion: Optional[str] = None
