from decimal import Decimal
from sqlalchemy import Boolean, CheckConstraint, Column, ForeignKey, Integer, Numeric, String

from app.config.database import Base


class Producto(Base):
    """Modelo mínimo compatible con tabla 'productos' de Persona 2 (docs/schema.sql)."""

    __tablename__ = "productos"
    __table_args__ = (
        CheckConstraint("stock_actual >= 0", name="ck_productos_stock_actual_no_negativo"),
        CheckConstraint("stock_minimo >= 0", name="ck_productos_stock_minimo_no_negativo"),
    )

    id_producto = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_categoria = Column(Integer, ForeignKey("categorias.id_categoria"), nullable=False)
    sku = Column(String(30), nullable=False, unique=True, index=True)
    codigo_barras = Column(String(13), nullable=True, unique=True, index=True)
    nombre = Column(String(100), nullable=False)
    precio_costo = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    pvp = Column(Numeric(10, 2), nullable=False)
    iva_tarifa = Column(Numeric(4, 2), nullable=False, default=Decimal("15.00"))
    stock_actual = Column(Integer, nullable=False, default=0)
    stock_minimo = Column(Integer, nullable=False, default=0)
    ubicacion = Column(String(80), nullable=True)
    activo = Column(Boolean, nullable=False, default=True)
