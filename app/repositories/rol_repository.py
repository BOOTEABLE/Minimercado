from typing import List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.rol import Rol


class RolRepository:
    """Capa de acceso a datos para la tabla 'roles'."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_all(self, solo_activos: bool = False) -> List[Rol]:
        query = self.db.query(Rol)
        if solo_activos:
            query = query.filter(Rol.activo.is_(True))
        return query.order_by(Rol.id_rol.asc()).all()

    def find_by_id(self, id_rol: int) -> Optional[Rol]:
        return self.db.query(Rol).filter(Rol.id_rol == id_rol).first()

    def find_by_nombre_ignore_case(self, nombre: str) -> Optional[Rol]:
        return self.db.query(Rol).filter(func.lower(Rol.nombre) == nombre.lower()).first()

    def save(self, rol: Rol) -> Rol:
        self.db.add(rol)
        self.db.commit()
        self.db.refresh(rol)
        return rol
