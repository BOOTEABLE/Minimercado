from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProductoBase(BaseModel):
    id_categoria: int = Field(..., gt=0, examples=[1], description="Categoría activa que clasifica el producto y define su unidad de medida")
    sku: str = Field(..., min_length=1, max_length=30, examples=["BEB-AGUA-600"], description="Código interno único del producto")
    codigo_barras: Optional[str] = Field(default=None, max_length=13, examples=["2000000000019"], description="Código EAN-13 comercial; si se omite se genera uno interno")
    generar_codigo_interno: bool = Field(default=False, description="Genera un EAN-13 interno aun cuando se haya enviado un código comercial")
    nombre: str = Field(..., min_length=2, max_length=100, examples=["Agua mineral 600 ml"])
    precio_costo: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=10, decimal_places=2)
    pvp: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2, examples=["0.75"])
    iva_tarifa: Decimal = Field(default=Decimal("15.00"), ge=0, le=100, max_digits=4, decimal_places=2, examples=["15.00"])
    stock_actual: int = Field(default=0, ge=0, description="Stock inicial; movimientos posteriores corresponden al Kardex")
    stock_minimo: int = Field(default=0, ge=0)
    ubicacion: Optional[str] = Field(default=None, max_length=80, examples=["Percha A1"])

    @field_validator("sku")
    @classmethod
    def normalizar_sku(cls, value: str) -> str:
        sku = " ".join(value.split()).upper()
        if not sku:
            raise ValueError("El SKU es obligatorio")
        return sku

    @field_validator("codigo_barras")
    @classmethod
    def normalizar_codigo_barras(cls, value: Optional[str]) -> Optional[str]:
        if value is None or not value.strip():
            return None
        codigo = value.strip()
        if not codigo.isdigit() or len(codigo) != 13:
            raise ValueError("El código de barras comercial debe tener exactamente 13 dígitos")
        return codigo

    @field_validator("nombre")
    @classmethod
    def normalizar_nombre(cls, value: str) -> str:
        nombre = " ".join(value.split())
        if not nombre:
            raise ValueError("El nombre del producto es obligatorio")
        return nombre

    @field_validator("ubicacion")
    @classmethod
    def normalizar_ubicacion(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        ubicacion = " ".join(value.split())
        return ubicacion or None


class ProductoRequest(ProductoBase):
    activo: bool = Field(default=True, description="Estado lógico inicial")


class ProductoUpdateRequest(ProductoBase):
    activo: bool = Field(..., description="Estado lógico del producto")


class ProductoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_producto: int
    id_categoria: int
    sku: str
    codigo_barras: Optional[str]
    nombre: str
    precio_costo: Decimal
    pvp: Decimal
    iva_tarifa: Decimal
    stock_actual: int
    stock_minimo: int
    ubicacion: Optional[str]
    activo: bool


class CodigoBarrasGeneradoResponse(BaseModel):
    codigo_barras: str = Field(..., examples=["2000000000019"], description="EAN-13 interno válido con dígito verificador")
