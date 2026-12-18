from typing import Dict, Optional
from pydantic import BaseModel, Field


class UsuarioCreateRequest(BaseModel):
    id_rol: int = Field(..., examples=[2], description="ID del perfil/rol asignado")
    cedula: str = Field(..., pattern=r"^\d{10}$", examples=["0926687856"], description="Cédula ecuatoriana de 10 dígitos")
    nombres_completos: str = Field(..., min_length=3, max_length=120, examples=["Emily Mabel Ortega Constante"])
    username: str = Field(..., min_length=4, max_length=40, examples=["eortega"])
    password: str = Field(
        ...,
        min_length=8,
        examples=["Cajero2026"],
        description="Mínimo 8 caracteres alfanuméricos (se encripta con BCrypt)",
    )
    estado: bool = Field(default=True)


class UsuarioUpdateRequest(BaseModel):
    id_rol: int = Field(..., examples=[2])
    cedula: str = Field(..., pattern=r"^\d{10}$", examples=["0926687856"])
    nombres_completos: str = Field(..., min_length=3, max_length=120, examples=["Emily Mabel Ortega Constante"])
    username: str = Field(..., min_length=4, max_length=40, examples=["eortega"])
    password: Optional[str] = Field(default=None, examples=["NuevaClave2026"])
    estado: Optional[bool] = Field(default=None)


class UsuarioResponse(BaseModel):
    id_usuario: int
    cedula: str
    nombres_completos: str
    username: str
    id_rol: int
    nombre_rol: str
    permisos: Dict[str, Dict[str, bool]]
    intentos_fallidos: int
    bloqueado: bool
    estado: bool

    @classmethod
    def from_entity(cls, u) -> "UsuarioResponse":
        return cls(
            id_usuario=u.id_usuario,
            cedula=u.cedula,
            nombres_completos=u.nombres_completos,
            username=u.username,
            id_rol=u.rol.id_rol if u.rol else u.id_rol,
            nombre_rol=u.rol.nombre if u.rol else "",
            permisos=u.rol.permisos_json if u.rol else {},
            intentos_fallidos=u.intentos_fallidos,
            bloqueado=u.bloqueado,
            estado=u.estado,
        )
