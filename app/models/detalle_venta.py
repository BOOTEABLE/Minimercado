from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base


class DetalleVenta(Base):
    __tablename__ = "detalle_ventas"
    __table_args__ = (CheckConstraint("cantidad > 0", name="ck_detalle_ventas_cantidad_positiva"),)

    id_detalle: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"), nullable=False)
    id_producto: Mapped[int] = mapped_column(ForeignKey("productos.id_producto"), nullable=False)
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    precio_unit: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    tarifa_iva: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    descuento: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    base_imponible: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    iva: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    id_promocion: Mapped[int | None] = mapped_column(ForeignKey("promociones.id_promocion"), nullable=True)
    nombre_producto: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    sku_producto: Mapped[str] = mapped_column(String(30), nullable=False, default="")
    codigo_barras: Mapped[str | None] = mapped_column(String(13), nullable=True)

    venta: Mapped["Venta"] = relationship("Venta", back_populates="detalles")
