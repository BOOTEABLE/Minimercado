from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class AuditoriaCreateRequest(BaseModel):
    modulo: str = Field(..., min_length=2, max_length=40, examples=["VENTAS"])
    accion: str = Field(..., min_length=2, max_length=120, examples=["ANULAR_VENTA"])
    detalle: Optional[str] = Field(default=None, examples=["Anulación de ticket #000012 autorizada por admin"])


class AuditoriaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_log: int
    id_usuario: Optional[int]
    modulo: str
    accion: str
    detalle: Optional[str]
    fecha_hora: datetime
