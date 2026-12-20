from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field


class CajaAbrirRequest(BaseModel):
    terminal_pos: str = Field(..., min_length=1, max_length=20)
    base_inicial: Decimal = Field(..., ge=Decimal("0.00"))


class CajaTurnoResponse(BaseModel):
    id_turno: int
    id_usuario: int
    terminal_pos: str
    base_inicial: Decimal
    saldo_esperado: Decimal
    estado: str
    fecha_apertura: datetime

    model_config = {"from_attributes": True}