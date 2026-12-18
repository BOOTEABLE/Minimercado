from typing import Generic, List, TypeVar
from pydantic import BaseModel, Field

from app.response.error_rest import ErrorRest

T = TypeVar("T")


class ResponseRest(BaseModel, Generic[T]):
    """Clase estándar de respuesta REST genérica según la Figura 1 de la Tarea T02.03."""

    data: List[T] = Field(default_factory=list, description="Lista de resultados devueltos")
    errors: List[ErrorRest] = Field(default_factory=list, description="Lista de errores (vacía si fue exitosa)")

    @classmethod
    def ok_list(cls, items: List[T]) -> "ResponseRest[T]":
        return cls(data=items, errors=[])

    @classmethod
    def ok(cls, item: T) -> "ResponseRest[T]":
        return cls(data=[item] if item is not None else [], errors=[])

    @classmethod
    def fail(cls, codigo: int, mensaje: str, campo: str | None = None) -> "ResponseRest[T]":
        return cls(data=[], errors=[ErrorRest(codigo=codigo, mensaje=mensaje, campo=campo)])

    @classmethod
    def fail_list(cls, errors: List[ErrorRest]) -> "ResponseRest[T]":
        return cls(data=[], errors=errors)
