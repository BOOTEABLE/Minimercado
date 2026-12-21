from pydantic import BaseModel, ConfigDict, Field, field_validator


UNIDADES_MEDIDA_ESTANDAR = (
    "UNIDAD", "KILOGRAMO", "GRAMO", "LITRO", "MILILITRO", "METRO", "CENTIMETRO", "CAJA", "PAQUETE",
)

_UNIDAD_ALIASES = {
    "UN": "UNIDAD", "UNIDAD": "UNIDAD", "KG": "KILOGRAMO", "KILOGRAMO": "KILOGRAMO", "KILOGRAMOS": "KILOGRAMO",
    "GR": "GRAMO", "G": "GRAMO", "GRAMO": "GRAMO", "GRAMOS": "GRAMO", "L": "LITRO", "LT": "LITRO",
    "LITRO": "LITRO", "LITROS": "LITRO", "ML": "MILILITRO", "MILILITRO": "MILILITRO", "MILILITROS": "MILILITRO",
    "M": "METRO", "METRO": "METRO", "CM": "CENTIMETRO", "CENTIMETRO": "CENTIMETRO", "CAJA": "CAJA", "PAQUETE": "PAQUETE",
}
_UNIDAD_NOMBRES = {
    "UNIDAD": "Unidad", "KILOGRAMO": "Kilogramo", "GRAMO": "Gramo", "LITRO": "Litro", "MILILITRO": "Mililitro",
    "METRO": "Metro", "CENTIMETRO": "Centímetro", "CAJA": "Caja", "PAQUETE": "Paquete",
}


class CategoriaBase(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=60, examples=["Bebidas"], description="Nombre único de la categoría")
    unidad_medida: str = Field(..., examples=["UNIDAD"], description="Unidad estándar; consulte GET /api/categorias/unidades-medida")

    @field_validator("nombre")
    @classmethod
    def validar_nombre(cls, value: str) -> str:
        nombre = " ".join(value.split())
        if not nombre:
            raise ValueError("El nombre de la categoría es obligatorio")
        return nombre

    @field_validator("unidad_medida")
    @classmethod
    def normalizar_unidad_medida(cls, value: str) -> str:
        unidad = _UNIDAD_ALIASES.get(value.strip().upper())
        if not unidad:
            raise ValueError(f"Unidad de medida no válida. Valores permitidos: {', '.join(UNIDADES_MEDIDA_ESTANDAR)}")
        return unidad


class CategoriaRequest(CategoriaBase):
    activo: bool = Field(default=True, description="Estado lógico inicial de la categoría")


class CategoriaUpdateRequest(CategoriaBase):
    activo: bool = Field(..., description="Estado lógico de la categoría")


class CategoriaResponse(CategoriaBase):
    model_config = ConfigDict(from_attributes=True)
    id_categoria: int
    activo: bool


class UnidadMedidaResponse(BaseModel):
    codigo: str = Field(..., examples=["UNIDAD"])
    nombre: str = Field(..., examples=["Unidad"])

    @classmethod
    def desde_codigo(cls, codigo: str) -> "UnidadMedidaResponse":
        return cls(codigo=codigo, nombre=_UNIDAD_NOMBRES[codigo])
