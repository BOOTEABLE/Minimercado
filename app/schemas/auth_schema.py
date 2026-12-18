from datetime import datetime
from pydantic import BaseModel, Field

from app.schemas.usuario_schema import UsuarioResponse


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, examples=["admin"])
    password: str = Field(..., min_length=1, examples=["Admin2026"])


class LoginResponse(BaseModel):
    token: str
    tipo: str = "Bearer"
    expira_en_minutos: int
    expira_en: datetime
    usuario: UsuarioResponse
