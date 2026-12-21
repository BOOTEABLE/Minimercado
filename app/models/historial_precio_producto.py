from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric

from app.config.database import Base


class HistorialPrecioProducto(Base):
    """Cambios de precio/tarifa disponibles para reimpresión de etiquetas (RF-03.12)."""

    __tablename__ = "historial_precios_producto"

    id_historial_precio = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False, index=True)
    pvp_anterior = Column(Numeric(10, 2), nullable=False)
    pvp_nuevo = Column(Numeric(10, 2), nullable=False)
    iva_tarifa_anterior = Column(Numeric(4, 2), nullable=False, default=Decimal("0.00"))
    iva_tarifa_nueva = Column(Numeric(4, 2), nullable=False, default=Decimal("0.00"))
    fecha_hora = Column(DateTime, nullable=False, default=datetime.now, index=True)
    disponible_reimpresion = Column(Boolean, nullable=False, default=True, index=True)
