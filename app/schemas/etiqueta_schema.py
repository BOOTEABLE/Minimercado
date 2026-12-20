from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class ProductoEtiquetaRequest(BaseModel):
    id_producto: int = Field(..., gt=0)
    cantidad_etiquetas: int = Field(default=1, ge=1, le=500)


class EtiquetasProductosRequest(BaseModel):
    productos: list[ProductoEtiquetaRequest] = Field(..., min_length=1, max_length=200)

    @field_validator("productos")
    @classmethod
    def sin_productos_repetidos(cls, value: list[ProductoEtiquetaRequest]) -> list[ProductoEtiquetaRequest]:
        ids = [item.id_producto for item in value]
        if len(ids) != len(set(ids)):
            raise ValueError("No se puede repetir un producto en la misma solicitud de etiquetas")
        return value


class EtiquetaPrecioResponse(BaseModel):
    id_producto: int
    nombre: str
    sku: str
    codigo_ean13: str
    unidad_medida: str
    precio_sin_iva: Decimal
    iva_tarifa: Decimal
    precio_con_iva: Decimal
    cantidad_etiquetas: int
    lote: Optional[str] = None
    fecha_caducidad: Optional[date] = None
    id_recepcion: Optional[int] = None
    fecha_recepcion: Optional[datetime] = None


class CambioPrecioEtiquetaResponse(BaseModel):
    id_historial_precio: int
    id_producto: int
    nombre: str
    sku: str
    codigo_ean13: str
    unidad_medida: str
    pvp_anterior: Decimal
    pvp_nuevo: Decimal
    iva_tarifa_anterior: Decimal
    iva_tarifa_nueva: Decimal
    precio_anterior_con_iva: Decimal
    precio_nuevo_con_iva: Decimal
    fecha_hora: datetime
    id_usuario: int
    disponible_reimpresion: bool


def precio_con_iva(pvp: Decimal, iva: Decimal) -> Decimal:
    return (Decimal(str(pvp)) * (Decimal("1") + Decimal(str(iva)) / Decimal("100"))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
