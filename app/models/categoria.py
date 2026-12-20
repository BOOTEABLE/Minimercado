from sqlalchemy import Boolean, Column, Integer, String

from app.config.database import Base


class Categoria(Base):
    """Modelo mínimo compatible con tabla 'categorias' de Persona 2 (docs/schema.sql)."""

    __tablename__ = "categorias"

    id_categoria = Column(Integer, primary_key=True, index=True, autoincrement=True)
    nombre = Column(String(60), nullable=False, unique=True)
    unidad_medida = Column(String(20), nullable=False)
    activo = Column(Boolean, nullable=False, default=True)
