from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pydantic import BaseModel, ConfigDict, Field, model_validator

CENT = Decimal("0.01")


class CajaAbrirRequest(BaseModel):
    terminal_pos: str = Field(..., min_length=1, max_length=20)
    base_inicial: Decimal = Field(..., ge=Decimal("0.00"))


class CajaArqueoCerrarRequest(BaseModel):
    saldo_declarado: Decimal | None = Field(default=None, ge=Decimal("0.00"))
    denominaciones: dict[str, int] | None = Field(default=None)
    observacion: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def resolver_monto_contado(self):
        if self.saldo_declarado is None and not self.denominaciones:
            raise ValueError("Debe enviar saldo_declarado o el desglose de denominaciones contadas")

        if self.denominaciones:
            acumulado = Decimal("0.00")
            for denom_str, cantidad in self.denominaciones.items():
                try:
                    valor_denom = Decimal(str(denom_str))
                except Exception as exc:
                    raise ValueError(f"Denominación inválida: {denom_str}") from exc
                if valor_denom <= Decimal("0.00") or cantidad < 0:
                    raise ValueError("Las denominaciones deben ser positivas y las cantidades >= 0")
                acumulado += (valor_denom * Decimal(cantidad))
            calculado = acumulado.quantize(CENT, rounding=ROUND_HALF_UP)
            if self.saldo_declarado is not None:
                declarado = Decimal(str(self.saldo_declarado)).quantize(CENT, rounding=ROUND_HALF_UP)
                if declarado != calculado:
                    raise ValueError(
                        f"El saldo_declarado ({declarado}) no coincide con la suma de denominaciones ({calculado})"
                    )
            self.saldo_declarado = calculado
        else:
            self.saldo_declarado = Decimal(str(self.saldo_declarado)).quantize(CENT, rounding=ROUND_HALF_UP)

        if self.observacion is not None:
            self.observacion = self.observacion.strip() or None
        return self


class CajaTurnoCiegoResponse(BaseModel):
    """Vista previa para pantalla de arqueo ciego: oculta saldo_esperado antes de cerrar."""
    model_config = ConfigDict(from_attributes=True)

    id_turno: int
    id_usuario: int
    terminal_pos: str
    base_inicial: Decimal
    estado: str
    fecha_apertura: datetime


class CajaTurnoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_turno: int
    id_usuario: int
    terminal_pos: str
    base_inicial: Decimal
    saldo_esperado: Decimal
    saldo_declarado: Decimal | None = None
    diferencia: Decimal | None = None
    tipo_resultado: str | None = None
    num_cierre: str | None = None
    observacion_cierre: str | None = None
    estado: str
    fecha_apertura: datetime
    fecha_cierre: datetime | None = None