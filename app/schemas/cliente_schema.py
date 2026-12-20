from decimal import Decimal
from pydantic import BaseModel, Field


class ClienteCreate(BaseModel):
    identificacion: str = Field(..., min_length=10, max_length=13)
    nombres: str = Field(..., min_length=2, max_length=120)
    consumidor_final: bool = False


class ClienteUpdate(BaseModel):
    identificacion: str = Field(..., min_length=10, max_length=13)
    nombres: str = Field(..., min_length=2, max_length=120)


class ClienteResponse(BaseModel):
    id_cliente: int
    identificacion: str
    nombres: str
    consumidor_final: bool

    model_config = {"from_attributes": True}


class ClientePreferenciasResponse(BaseModel):
    id_cliente: int
    identificacion: str
    nombres: str
    total_compras: int
    monto_acumulado: Decimal
    top_productos: list[str]