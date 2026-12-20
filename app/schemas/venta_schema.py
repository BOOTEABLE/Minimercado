from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class DescuentoRequest(BaseModel):
    tipo: str
    valor: Decimal = Field(gt=0)
    id_autorizador: int | None = None
    username_admin: str | None = None
    password_admin: str | None = None


class LineaCarritoRequest(BaseModel):
    id_producto: int
    cantidad: int = Field(gt=0)
    precio_unit: Decimal = Field(gt=0)
    tarifa_iva: Decimal
    descuento: DescuentoRequest | None = None


class BuscarProductoResponse(BaseModel):
    id_producto: int
    codigo_barras: str | None = None
    sku: str
    nombre: str
    pvp: Decimal
    iva_tarifa: Decimal
    stock: int


class VentaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_venta: int
    num_ticket: str
    estado: str
    subtotal: Decimal
    descuento: Decimal
    base_iva_15: Decimal
    base_iva_0: Decimal
    iva_total: Decimal
    total: Decimal
    fecha_hora: datetime


class ConfirmarVentaRequest(BaseModel):
    id_cliente: int | None = None
    identificacion_cliente: str | None = None
    lineas: list[LineaCarritoRequest] = Field(min_length=1)
    descuento_total: DescuentoRequest | None = None

    @model_validator(mode="after")
    def validar_cliente(self):
        if self.id_cliente is None and not self.identificacion_cliente:
            raise ValueError("Indique id_cliente o identificacion_cliente")
        return self
