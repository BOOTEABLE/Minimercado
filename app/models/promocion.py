from datetime import date
from decimal import Decimal
from sqlalchemy import Boolean, Column, Date, Integer, Numeric, String
from app.config.database import Base


class Promocion(Base):
    __tablename__ = "promociones"
    id_promocion = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(120), nullable=False)
    tipo = Column(String(20), nullable=False)  # porcentaje | valor
    valor = Column(Numeric(12, 2), nullable=False)
    alcance = Column(String(20), nullable=False)  # producto | total
    id_producto = Column(Integer, nullable=True)  # FK pendiente (Persona 2)
    fecha_inicio = Column(Date, nullable=False)
    fecha_fin = Column(Date, nullable=False)
    activa = Column(Boolean, nullable=False, default=True)
