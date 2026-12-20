from pydantic import BaseModel, ConfigDict, Field


class ProveedorRequest(BaseModel):
    ruc: str = Field(
        ...,
        min_length=13,
        max_length=13,
        examples=["1790016919001"],
        description="RUC ecuatoriano válido de 13 dígitos",
    )
    razon_social: str = Field(
        ...,
        min_length=2,
        max_length=120,
        examples=["Distribuidora Alimentos Ecuador S.A."],
        description="Razón social del proveedor",
    )
    condicion_pago: str = Field(
        ...,
        min_length=2,
        max_length=20,
        examples=["Crédito 30 días"],
        description="Condición comercial de pago (ej. Contado, Crédito 15 días, Crédito 30 días)",
    )
    activo: bool = Field(default=True, description="Estado lógico del proveedor")


class ProveedorUpdateRequest(BaseModel):
    ruc: str = Field(
        ...,
        min_length=13,
        max_length=13,
        examples=["1790016919001"],
        description="RUC ecuatoriano válido de 13 dígitos",
    )
    razon_social: str = Field(
        ...,
        min_length=2,
        max_length=120,
        examples=["Distribuidora Alimentos Ecuador S.A."],
    )
    condicion_pago: str = Field(
        ...,
        min_length=2,
        max_length=20,
        examples=["Contado"],
    )
    activo: bool = Field(default=True)


class ProveedorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_proveedor: int
    ruc: str
    razon_social: str
    condicion_pago: str
    activo: bool
