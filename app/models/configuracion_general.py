from datetime import datetime
from decimal import Decimal
from sqlalchemy import Column, DateTime, Integer, Numeric, String

from app.config.database import Base


class ConfiguracionGeneral(Base):
    """Entidad ConfiguracionGeneral — Tabla 'configuracion_general' (RF-01.09 al RF-01.12)."""

    __tablename__ = "configuracion_general"

    id_config = Column(Integer, primary_key=True, index=True, autoincrement=True)

    # RF-01.09: Datos del establecimiento
    razon_social = Column(String(150), nullable=False)
    nombre_comercial = Column(String(150), nullable=False)
    ruc = Column(String(13), nullable=False)
    direccion = Column(String(250), nullable=False)
    telefono = Column(String(25), nullable=False)
    logo_url = Column(String(300), nullable=True)

    # RF-01.10: Impuestos y moneda
    moneda = Column(String(10), nullable=False, default="USD")
    decimales_moneda = Column(Integer, nullable=False, default=2)
    iva_tarifa_general = Column(Numeric(5, 2), nullable=False, default=Decimal("15.00"))
    iva_tarifa_cero = Column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))

    # RF-01.11: Secuenciales y tickets
    secuencial_venta = Column(Integer, nullable=False, default=1)
    secuencial_orden_compra = Column(Integer, nullable=False, default=1)
    secuencial_cierre_caja = Column(Integer, nullable=False, default=1)
    ticket_encabezado = Column(String(250), nullable=True)
    ticket_pie_pagina = Column(String(250), nullable=True)

    # RF-01.12: Umbrales de alerta de inventario
    umbral_stock_bajo_global = Column(Integer, nullable=False, default=10)
    dias_alerta_caducidad = Column(Integer, nullable=False, default=15)

    actualizado_en = Column(DateTime, nullable=False, default=datetime.now)
