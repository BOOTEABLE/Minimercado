from datetime import datetime
from decimal import Decimal
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.config.database import Base


class ProveedorProducto(Base):
    """Tabla auxiliar para asociar productos con proveedores, costo de referencia y plazo (RF-02.04)."""

    __tablename__ = "proveedor_productos"
    __table_args__ = (
        UniqueConstraint("id_proveedor", "id_producto", name="uq_proveedor_producto"),
    )

    id_proveedor_producto = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_proveedor = Column(Integer, ForeignKey("proveedores.id_proveedor"), nullable=False, index=True)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False, index=True)
    costo_referencia = Column(Numeric(10, 2), nullable=False)
    plazo_entrega_dias = Column(Integer, nullable=False, default=0)
    activo = Column(Boolean, nullable=False, default=True)
    actualizado_en = Column(DateTime, nullable=False, default=datetime.now)

    proveedor = relationship("Proveedor", lazy="joined")
    producto = relationship("Producto", lazy="joined")


class HistorialCostoProveedor(Base):
    """Tabla auxiliar inmutable para evolución histórica de costos unitarios por proveedor (RF-02.08)."""

    __tablename__ = "historial_costos_proveedor"

    id_historial_costo = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_proveedor = Column(Integer, ForeignKey("proveedores.id_proveedor"), nullable=False, index=True)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False, index=True)
    costo_unitario = Column(Numeric(10, 2), nullable=False)
    fecha_registro = Column(DateTime, nullable=False, default=datetime.now, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)
    observacion = Column(String(200), nullable=True)
