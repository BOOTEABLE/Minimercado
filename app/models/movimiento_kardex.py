from datetime import datetime
from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, String

from app.config.database import Base


class MovimientoKardex(Base):
    """Modelo mínimo compatible con tabla 'movimientos_kardex' de Persona 2 (docs/schema.sql)."""

    __tablename__ = "movimientos_kardex"
    __table_args__ = (
        CheckConstraint("saldo_resultante >= 0", name="ck_kardex_saldo_no_negativo"),
    )

    id_movimiento = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_producto = Column(Integer, ForeignKey("productos.id_producto"), nullable=False, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False, index=True)
    tipo = Column(String(20), nullable=False)
    cantidad = Column(Integer, nullable=False)
    saldo_resultante = Column(Integer, nullable=False)
    motivo = Column(String(200), nullable=True)
    fecha_hora = Column(DateTime, nullable=False, default=datetime.now, index=True)
