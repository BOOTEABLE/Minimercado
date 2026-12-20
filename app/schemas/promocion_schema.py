from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class PromocionRequest(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)
    tipo: str
    valor: Decimal = Field(gt=0)
    alcance: str
    id_producto: int | None = None
    fecha_inicio: date
    fecha_fin: date
    activa: bool = True

    @model_validator(mode="after")
    def validar(self):
        if self.tipo not in {"porcentaje", "valor"} or self.alcance not in {"producto", "total"} or self.fecha_fin < self.fecha_inicio:
            raise ValueError("Tipo, alcance o rango de fechas inválido")
        if self.alcance == "producto" and self.id_producto is None:
            raise ValueError("Promoción de producto requiere id_producto")
        return self


class PromocionResponse(PromocionRequest):
    model_config = ConfigDict(from_attributes=True)
    id_promocion: int
