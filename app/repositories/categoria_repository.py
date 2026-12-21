from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.categoria import Categoria


class CategoriaRepository:
    """Capa de acceso a datos para la tabla ``categorias``."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_all(self, solo_activas: bool = False, buscar: Optional[str] = None) -> list[Categoria]:
        query = self.db.query(Categoria)
        if solo_activas:
            query = query.filter(Categoria.activo.is_(True))
        if buscar:
            query = query.filter(func.lower(Categoria.nombre).like(f"%{buscar.strip().lower()}%"))
        return query.order_by(Categoria.nombre.asc(), Categoria.id_categoria.asc()).all()

    def find_by_id(self, id_categoria: int) -> Optional[Categoria]:
        return self.db.query(Categoria).filter(Categoria.id_categoria == id_categoria).first()

    def find_by_nombre(self, nombre: str) -> Optional[Categoria]:
        return self.db.query(Categoria).filter(func.lower(Categoria.nombre) == nombre.lower()).first()

    def save(self, categoria: Categoria) -> Categoria:
        self.db.add(categoria)
        self.db.commit()
        self.db.refresh(categoria)
        return categoria
