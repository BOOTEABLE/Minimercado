from typing import Optional
from pydantic import BaseModel, Field


class ErrorRest(BaseModel):
    """Clase estándar de error según la Figura 1 de la Tarea T02.03."""

    codigo: int = Field(..., examples=[400], description="Código HTTP o interno del error")
    mensaje: str = Field(..., examples=["La cédula ingresada no es válida"], description="Mensaje descriptivo")
    campo: Optional[str] = Field(default=None, examples=["cedula"], description="Campo asociado al error")
