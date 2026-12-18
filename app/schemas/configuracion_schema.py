from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class EstablecimientoRequest(BaseModel):
    razon_social: str = Field(..., min_length=2, max_length=150, examples=["MINIMERCADO GRUPO 03 S.A."])
    nombre_comercial: str = Field(..., min_length=2, max_length=150, examples=["Minimercado Grupo 03"])
    ruc: str = Field(..., pattern=r"^\d{13}$", examples=["1790016919001"], description="RUC ecuatoriano de 13 dígitos")
    direccion: str = Field(..., min_length=3, max_length=250, examples=["Av. 12 de Octubre y Patria, Quito"])
    telefono: str = Field(..., min_length=7, max_length=25, examples=["02-2555123"])
    logo_url: Optional[str] = Field(default=None, max_length=300, examples=["https://minimercado.ups.edu.ec/logo.png"])


class ImpuestosRequest(BaseModel):
    moneda: str = Field(default="USD", min_length=2, max_length=10, examples=["USD"])
    decimales_moneda: int = Field(default=2, ge=0, le=4, examples=[2])
    iva_tarifa_general: Decimal = Field(default=Decimal("15.00"), ge=0, le=100, examples=["15.00"])
    iva_tarifa_cero: Decimal = Field(default=Decimal("0.00"), ge=0, le=100, examples=["0.00"])


class SecuencialesRequest(BaseModel):
    secuencial_venta: int = Field(..., ge=1, examples=[1])
    secuencial_orden_compra: int = Field(..., ge=1, examples=[1])
    secuencial_cierre_caja: int = Field(..., ge=1, examples=[1])
    ticket_encabezado: Optional[str] = Field(default=None, max_length=250)
    ticket_pie_pagina: Optional[str] = Field(default=None, max_length=250)


class UmbralesRequest(BaseModel):
    umbral_stock_bajo_global: int = Field(..., ge=1, examples=[10])
    dias_alerta_caducidad: int = Field(..., ge=1, examples=[15])


class ConfiguracionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_config: int
    razon_social: str
    nombre_comercial: str
    ruc: str
    direccion: str
    telefono: str
    logo_url: Optional[str]
    moneda: str
    decimales_moneda: int
    iva_tarifa_general: Decimal
    iva_tarifa_cero: Decimal
    secuencial_venta: int
    secuencial_orden_compra: int
    secuencial_cierre_caja: int
    ticket_encabezado: Optional[str]
    ticket_pie_pagina: Optional[str]
    umbral_stock_bajo_global: int
    dias_alerta_caducidad: int
    actualizado_en: datetime
