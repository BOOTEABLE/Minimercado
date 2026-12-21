from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


EstadoStock = Literal["Normal", "Stock Bajo", "Agotado"]
TipoAlertaInventario = Literal["STOCK_BAJO", "AGOTADO", "PROXIMO_A_CADUCAR", "CADUCADO"]


class StockProductoResponse(BaseModel):
    id_producto: int
    sku: str
    nombre: str
    id_categoria: int
    categoria: str
    unidad_medida: str
    stock_actual: int
    stock_minimo: int
    umbral_aplicado: int = Field(description="Stock mínimo del producto si es mayor que cero; en caso contrario, umbral global")
    estado_stock: EstadoStock
    ubicacion: Optional[str] = None
    activo: bool


class LoteUbicacionResponse(BaseModel):
    lote: str
    fecha_caducidad: Optional[date] = None
    cantidad_ingresada_stock: int


class UbicacionProductoResponse(BaseModel):
    id_producto: int
    sku: str
    nombre: str
    id_categoria: int
    categoria: str
    ubicacion: Optional[str] = Field(default=None, description="Ubicación física declarada, por ejemplo: Bodega 1 / Pasillo A / Percha 3")
    lotes: list[LoteUbicacionResponse] = Field(default_factory=list)


class UbicacionProductoRequest(BaseModel):
    ubicacion: Optional[str] = Field(default=None, max_length=80, examples=["Bodega 1 / Pasillo A / Percha 3"])

    @field_validator("ubicacion")
    @classmethod
    def normalizar_ubicacion(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return " ".join(value.split()) or None


class AlertaInventarioResponse(BaseModel):
    tipo: TipoAlertaInventario
    mensaje: str
    id_producto: int
    sku: str
    nombre: str
    id_categoria: int
    categoria: str
    ubicacion: Optional[str] = None
    stock_actual: Optional[int] = None
    umbral_aplicado: Optional[int] = None
    lote: Optional[str] = None
    fecha_caducidad: Optional[date] = None
    dias_para_caducar: Optional[int] = None
