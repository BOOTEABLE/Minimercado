from datetime import datetime
from sqlalchemy import CheckConstraint, Column, Date, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.config.database import Base

DISCREPANCIA_FALTANTE = "Faltante"
DISCREPANCIA_SOBRANTE = "Sobrante"
DISCREPANCIA_DANADO = "Producto dañado"

TIPOS_DISCREPANCIA = (
    DISCREPANCIA_FALTANTE,
    DISCREPANCIA_SOBRANTE,
    DISCREPANCIA_DANADO,
)


class RecepcionCompra(Base):
    """Tabla auxiliar para registrar recepciones parciales/totales de órdenes de compra (RF-03.07, RF-03.08)."""

    __tablename__ = "recepciones_compra"

    id_recepcion = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_orden = Column(Integer, ForeignKey("ordenes_compra.id_orden"), nullable=False, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False, index=True)
    numero_factura = Column(String(50), nullable=False)
    observaciones = Column(String(250), nullable=True)
    fecha_recepcion = Column(DateTime, nullable=False, default=datetime.now, index=True)

    orden = relationship("OrdenCompra", lazy="joined")
    detalles = relationship(
        "DetalleRecepcionCompra",
        back_populates="recepcion",
        cascade="all, delete-orphan",
        lazy="joined",
    )


class DetalleRecepcionCompra(Base):
    """Tabla auxiliar para lote, caducidad y discrepancias por producto en cada recepción (RF-03.07, RF-03.08)."""

    __tablename__ = "detalle_recepcion_compra"
    __table_args__ = (
        CheckConstraint("cantidad_recibida >= 0", name="ck_det_rec_cantidad_no_negativa"),
        CheckConstraint("cantidad_ingresada_stock >= 0", name="ck_det_rec_ingresada_no_negativa"),
    )

    id_detalle_recepcion = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_recepcion = Column(Integer, ForeignKey("recepciones_compra.id_recepcion"), nullable=False, index=True)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False, index=True)
    lote = Column(String(50), nullable=False)
    fecha_caducidad = Column(Date, nullable=True)
    cantidad_esperada = Column(Integer, nullable=False)
    cantidad_recibida = Column(Integer, nullable=False)
    cantidad_ingresada_stock = Column(Integer, nullable=False)
    precio_costo = Column(Numeric(10, 2), nullable=False)
    tipo_discrepancia = Column(String(30), nullable=True)
    cantidad_discrepancia = Column(Integer, nullable=False, default=0)
    observacion_discrepancia = Column(String(200), nullable=True)

    recepcion = relationship("RecepcionCompra", back_populates="detalles")
    producto = relationship("Producto", lazy="joined")
