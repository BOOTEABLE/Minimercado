from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base


class DetalleVenta(Base):
    __tablename__ = "detalle_ventas"
    __table_args__ = (CheckConstraint("cantidad > 0", name="ck_detalle_ventas_cantidad_positiva"),)

    id_detalle: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    id_venta: Mapped[int] = mapped_column(ForeignKey("ventas.id_venta"), nullable=False)
    # Persona 2 aún no ha integrado el modelo Producto en esta rama.
    # Se conserva la FK real; tests/test_persona4.py registra un stub de productos.
    id_producto: Mapped[int] = mapped_column(ForeignKey("productos.id_producto"), nullable=False)
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    precio_unit: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    venta: Mapped["Venta"] = relationship("Venta", back_populates="detalles")
