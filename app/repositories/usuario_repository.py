from typing import List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.usuario import Usuario


class UsuarioRepository:
    """Capa de acceso a datos para la tabla 'usuarios'."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_all(self, solo_activos: bool = False) -> List[Usuario]:
        query = self.db.query(Usuario)
        if solo_activos:
            query = query.filter(Usuario.estado.is_(True))
        return query.order_by(Usuario.id_usuario.asc()).all()

    def find_by_id(self, id_usuario: int) -> Optional[Usuario]:
        return self.db.query(Usuario).filter(Usuario.id_usuario == id_usuario).first()

    def find_by_username_ignore_case(self, username: str) -> Optional[Usuario]:
        return self.db.query(Usuario).filter(func.lower(Usuario.username) == username.lower()).first()

    def find_by_cedula(self, cedula: str) -> Optional[Usuario]:
        return self.db.query(Usuario).filter(Usuario.cedula == cedula).first()

    def save(self, usuario: Usuario) -> Usuario:
        self.db.add(usuario)
        self.db.commit()
        self.db.refresh(usuario)
        return usuario
