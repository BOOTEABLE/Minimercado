from datetime import datetime
from decimal import Decimal
from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.config.database import Base

ESTADO_OC_PENDIENTE = "Pendiente"
ESTADO_OC_ENVIADA = "Enviada"
ESTADO_OC_RECIBIDA_PARCIAL = "Recibida parcialmente"
ESTADO_OC_RECIBIDA_TOTAL = "Recibida totalmente"
ESTADO_OC_ANULADA = "Anulada"

ESTADOS_ORDEN_COMPRA = (
    ESTADO_OC_PENDIENTE,
    ESTADO_OC_ENVIADA,
    ESTADO_OC_RECIBIDA_PARCIAL,
    ESTADO_OC_RECIBIDA_TOTAL,
    ESTADO_OC_ANULADA,
)


class OrdenCompra(Base):
    """Entidad OrdenCompra — Tabla 'ordenes_compra' según docs/schema.sql (RF-02.05 al RF-02.07)."""

    __tablename__ = "ordenes_compra"

    id_orden = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_proveedor = Column(Integer, ForeignKey("proveedores.id_proveedor"), nullable=False, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False, index=True)
    secuencial = Column(String(25), nullable=False, unique=True, index=True)
    estado = Column(String(25), nullable=False, default=ESTADO_OC_PENDIENTE, index=True)
    total = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    fecha_emision = Column(DateTime, nullable=False, default=datetime.now, index=True)

    proveedor = relationship("Proveedor", lazy="joined")
    detalles = relationship(
        "DetalleOrdenCompra",
        back_populates="orden",
        cascade="all, delete-orphan",
        lazy="joined",
    )


class DetalleOrdenCompra(Base):
    """Entidad DetalleOrdenCompra — Tabla 'detalle_orden_compra' según docs/schema.sql (RF-02.05)."""

    __tablename__ = "detalle_orden_compra"
    __table_args__ = (
        CheckConstraint("cantidad_solicitada > 0", name="ck_detalle_oc_cantidad_positiva"),
    )

    id_detalle_oc = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_orden = Column(Integer, ForeignKey("ordenes_compra.id_orden"), nullable=False, index=True)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False, index=True)
    cantidad_solicitada = Column(Integer, nullable=False)
    precio_costo = Column(Numeric(10, 2), nullable=False)

    orden = relationship("OrdenCompra", back_populates="detalles")
    producto = relationship("Producto", lazy="joined")
