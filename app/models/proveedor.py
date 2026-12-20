from sqlalchemy import Boolean, Column, Integer, String

from app.config.database import Base


class Proveedor(Base):
    """Entidad Proveedor — Tabla 'proveedores' según docs/schema.sql (RF-02.01 al RF-02.03)."""

    __tablename__ = "proveedores"

    id_proveedor = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ruc = Column(String(13), nullable=False, unique=True, index=True)
    razon_social = Column(String(120), nullable=False)
    condicion_pago = Column(String(20), nullable=False)
    activo = Column(Boolean, nullable=False, default=True)
