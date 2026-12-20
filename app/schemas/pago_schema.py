import re
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

MEDIOS_PAGO_VALIDOS = {"EFECTIVO", "TARJETA", "TRANSFERENCIA"}
REF_REGEX = re.compile(r"^\d{6,12}$")


class PagoItemRequest(BaseModel):
    medio_pago: str = Field(..., min_length=1, max_length=20)
    monto: Decimal = Field(..., gt=Decimal("0.00"))
    referencia: str | None = Field(default=None, max_length=20)

    @model_validator(mode="after")
    def validar_medio_y_referencia(self):
        medio = self.medio_pago.strip().upper()
        if medio not in MEDIOS_PAGO_VALIDOS:
            raise ValueError(f"Medio de pago inválido. Use uno de: {sorted(MEDIOS_PAGO_VALIDOS)}")
        self.medio_pago = medio

        if medio in {"TARJETA", "TRANSFERENCIA"}:
            ref = (self.referencia or "").strip()
            if not REF_REGEX.match(ref):
                raise ValueError("Tarjeta o transferencia requiere referencia numérica de 6 a 12 dígitos")
            self.referencia = ref
        else:
            self.referencia = self.referencia.strip() if self.referencia else None
        return self


class RegistrarPagosRequest(BaseModel):
    id_venta: int
    pagos: list[PagoItemRequest] = Field(..., min_length=1)


class PagoItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_pago: int
    id_venta: int
    medio_pago: str
    monto: Decimal
    referencia: str | None = None


class ResumenCobroResponse(BaseModel):
    id_venta: int
    total_venta: Decimal
    total_recibido: Decimal
    efectivo_neto_caja: Decimal
    vuelto: Decimal
    pagos: list[PagoItemResponse]