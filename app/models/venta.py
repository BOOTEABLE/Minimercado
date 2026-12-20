from datetime import datetime
from decimal import Decimal
from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship
from app.config.database import Base


class Venta(Base):
    __tablename__ = "ventas"
    id_venta = Column(Integer, primary_key=True, autoincrement=True)
    id_turno = Column(Integer, nullable=False)  # FK pendiente (Persona 5)
    id_cliente = Column(Integer, nullable=False)  # FK pendiente (Persona 5)
    cliente_identificacion = Column(String(13), nullable=True)
    cliente_nombre = Column(String(120), nullable=True)
    id_usuario = Column(Integer, nullable=False)  # FK pendiente (Persona 1)
    id_autorizador = Column(Integer, nullable=True)  # FK pendiente (Persona 1)
    num_ticket = Column(String(25), nullable=False, unique=True)
    estado = Column(String(20), nullable=False, default="COMPLETADA")
    subtotal = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    descuento = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    base_iva_15 = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    base_iva_0 = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    iva_total = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    total = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    fecha_hora = Column(DateTime, nullable=False, default=datetime.now)
    detalles = relationship("DetalleVenta", back_populates="venta", cascade="all, delete-orphan")


class DetalleVenta(Base):
    __tablename__ = "detalle_ventas"
    id_detalle = Column(Integer, primary_key=True, autoincrement=True)
    id_venta = Column(Integer, ForeignKey("ventas.id_venta"), nullable=False, index=True)
    id_producto = Column(Integer, nullable=False)  # FK pendiente (Persona 2)
    cantidad = Column(Integer, nullable=False)
    precio_unit = Column(Numeric(12, 2), nullable=False)
    tarifa_iva = Column(Numeric(5, 2), nullable=False)
    subtotal = Column(Numeric(12, 2), nullable=False)
    descuento = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    base_imponible = Column(Numeric(12, 2), nullable=False)
    iva = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    id_autorizador = Column(Integer, nullable=True)  # FK pendiente (Persona 1)
    estado = Column(String(20), nullable=False, default="ACTIVO")
    venta = relationship("Venta", back_populates="detalles")
