from sqlalchemy import Boolean, Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.config.database import Base


class Usuario(Base):
    """Entidad Usuario — Tabla 'usuarios' según ERD de SDD T02.02 (RF-01.02, RF-01.03, RNF-02)."""

    __tablename__ = "usuarios"

    id_usuario = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_rol = Column(Integer, ForeignKey("roles.id_rol"), nullable=False)
    cedula = Column(String(10), nullable=False, unique=True, index=True)
    nombres_completos = Column(String(120), nullable=False)
    username = Column(String(40), nullable=False, unique=True, index=True)
    password_hash = Column(String(120), nullable=False)
    intentos_fallidos = Column(Integer, nullable=False, default=0)
    bloqueado = Column(Boolean, nullable=False, default=False)
    estado = Column(Boolean, nullable=False, default=True)

    rol = relationship("Rol", back_populates="usuarios", lazy="joined")

    def incrementar_intentos_fallidos(self, max_intentos: int = 3) -> None:
        self.intentos_fallidos = (self.intentos_fallidos or 0) + 1
        if self.intentos_fallidos >= max_intentos:
            self.bloqueado = True

    def reiniciar_intentos_fallidos(self) -> None:
        self.intentos_fallidos = 0

    def desbloquear_cuenta(self) -> None:
        self.bloqueado = False
        self.intentos_fallidos = 0
