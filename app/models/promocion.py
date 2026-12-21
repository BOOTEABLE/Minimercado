from datetime import date
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.config.database import Base


class Promocion(Base):
    __tablename__ = "promociones"
    __table_args__ = (
        CheckConstraint("tipo IN ('porcentaje', 'valor')", name="ck_promociones_tipo"),
        CheckConstraint("valor > 0", name="ck_promociones_valor_positivo"),
        CheckConstraint("alcance IN ('producto', 'total')", name="ck_promociones_alcance"),
        CheckConstraint("fecha_fin >= fecha_inicio", name="ck_promociones_rango_fecha"),
    )

    id_promocion: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    alcance: Mapped[str] = mapped_column(String(20), nullable=False)
    id_producto: Mapped[int | None] = mapped_column(ForeignKey("productos.id_producto"), nullable=True)
    fecha_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    fecha_fin: Mapped[date] = mapped_column(Date, nullable=False)
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
