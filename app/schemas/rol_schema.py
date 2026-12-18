from typing import Dict
from pydantic import BaseModel, ConfigDict, Field


class RolRequest(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=40, examples=["Supervisor"])
    permisos_json: Dict[str, Dict[str, bool]] = Field(
        ...,
        examples=[{"ventas": {"lectura": True, "creacion": True, "modificacion": False, "anulacion": True}}],
        description="Permisos granulares por módulo (lectura, creacion, modificacion, anulacion)",
    )
    activo: bool = Field(default=True)


class RolResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_rol: int
    nombre: str
    permisos_json: Dict[str, Dict[str, bool]]
    activo: bool
