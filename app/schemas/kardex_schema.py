from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


TipoMovimientoManual = Literal["ENTRADA", "SALIDA"]


class MovimientoKardexRequest(BaseModel):
    id_producto: int = Field(..., gt=0)
    tipo: TipoMovimientoManual = Field(..., description="ENTRADA incrementa el stock; SALIDA lo disminuye")
    cantidad: int = Field(..., gt=0)
    motivo: str = Field(..., min_length=3, max_length=200, examples=["Reposición desde bodega"])

    @field_validator("motivo")
    @classmethod
    def normalizar_motivo(cls, value: str) -> str:
        motivo = " ".join(value.split())
        if not motivo:
            raise ValueError("El motivo es obligatorio")
        return motivo


class TomaFisicaRequest(BaseModel):
    id_producto: int = Field(..., gt=0)
    cantidad_fisica: int = Field(..., ge=0, description="Unidades contadas físicamente")


class TomaFisicaResponse(BaseModel):
    id_producto: int
    sku: str
    nombre: str
    stock_sistema: int
    stock_fisico: int
    diferencia: int = Field(description="Stock físico menos stock del sistema")
    tipo_ajuste_sugerido: Optional[Literal["AJUSTE_ENTRADA", "AJUSTE_SALIDA"]] = None
    requiere_ajuste: bool


class AjusteInventarioRequest(TomaFisicaRequest):
    motivo: str = Field(..., min_length=3, max_length=200, examples=["Toma física mensual autorizada"])

    @field_validator("motivo")
    @classmethod
    def normalizar_motivo(cls, value: str) -> str:
        motivo = " ".join(value.split())
        if not motivo:
            raise ValueError("El motivo es obligatorio")
        return motivo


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
