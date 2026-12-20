from datetime import datetime
from decimal import Decimal
from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.config.database import Base


class CajaTurno(Base):
    __tablename__ = "cajas_turno"

    id_turno: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    id_usuario: Mapped[int] = mapped_column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    terminal_pos: Mapped[str] = mapped_column(String(20), nullable=False)
    base_inicial: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    saldo_esperado: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    saldo_declarado: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    diferencia: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    tipo_resultado: Mapped[str | None] = mapped_column(String(20), nullable=True)  # CUADRADO | SOBRANTE | FALTANTE
    num_cierre: Mapped[str | None] = mapped_column(String(25), unique=True, nullable=True)
    observacion_cierre: Mapped[str | None] = mapped_column(String(255), nullable=True)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="ABIERTA")
    fecha_apertura: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    fecha_cierre: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)