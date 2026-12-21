from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base


class Venta(Base):
    __tablename__ = "ventas"

    id_venta: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    id_turno: Mapped[int] = mapped_column(Integer, ForeignKey("cajas_turno.id_turno"), nullable=False)
    id_cliente: Mapped[int] = mapped_column(Integer, ForeignKey("clientes.id_cliente"), nullable=False)
    # Nullable para conservar ventas/importaciones anteriores creadas por módulos integrados; POS siempre informa el cajero.
    id_usuario: Mapped[int | None] = mapped_column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    id_autorizador: Mapped[int | None] = mapped_column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    num_ticket: Mapped[str] = mapped_column(String(25), unique=True, nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    descuento: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    iva_total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    base_iva_15: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    base_iva_0: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="COMPLETADA")
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    detalles: Mapped[list["DetalleVenta"]] = relationship(
        "DetalleVenta", back_populates="venta", cascade="all, delete-orphan"
    )
