from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.config.database import Base


class Pago(Base):
    __tablename__ = "pagos"
    __table_args__ = (
        CheckConstraint("monto > 0", name="ck_pagos_monto_positivo"),
    )

    id_pago: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"), nullable=False, index=True)
    medio_pago: Mapped[str] = mapped_column(String(20), nullable=False)  # EFECTIVO | TARJETA | TRANSFERENCIA
    monto: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    referencia: Mapped[str | None] = mapped_column(String(20), nullable=True)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())