from sqlalchemy import Boolean, Column, Integer, JSON, String
from sqlalchemy.orm import relationship

from app.config.database import Base


class Rol(Base):
    """Entidad Rol — Tabla 'roles' según ERD de SDD T02.02 (RF-01.01)."""

    __tablename__ = "roles"

    id_rol = Column(Integer, primary_key=True, index=True, autoincrement=True)
    nombre = Column(String(40), nullable=False, unique=True)
    permisos_json = Column(JSON, nullable=False, default=dict)
    activo = Column(Boolean, nullable=False, default=True)

    usuarios = relationship("Usuario", back_populates="rol")

    def asignar_permiso(self, modulo: str, accion: str, permitido: bool) -> None:
        permisos = dict(self.permisos_json or {})
        permisos_mod = dict(permisos.get(modulo, {}))
        permisos_mod[accion] = permitido
        permisos[modulo] = permisos_mod
        self.permisos_json = permisos

    def validar_acceso(self, modulo: str, accion: str) -> bool:
        if not self.activo or not self.permisos_json:
            return False
        return bool(self.permisos_json.get(modulo, {}).get(accion, False))
