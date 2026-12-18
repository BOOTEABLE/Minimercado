from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text

from app.config.database import Base


class AuditoriaLog(Base):
    """Entidad AuditoriaLog — Tabla 'auditoria_logs' según ERD de SDD T02.02 (RF-01.04)."""

    __tablename__ = "auditoria_logs"

    id_log = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True, index=True)
    modulo = Column(String(40), nullable=False, index=True)
    accion = Column(String(120), nullable=False)
    detalle = Column(Text, nullable=True)
    fecha_hora = Column(DateTime, nullable=False, default=datetime.now, index=True)
