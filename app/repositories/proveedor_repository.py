from typing import List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.proveedor import Proveedor


class ProveedorRepository:
    """Capa de acceso a datos para la tabla 'proveedores'."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_all(self, solo_activos: bool = False, buscar: Optional[str] = None) -> List[Proveedor]:
        query = self.db.query(Proveedor)
        if solo_activos:
            query = query.filter(Proveedor.activo.is_(True))
        if buscar:
            termino = f"%{buscar.strip().lower()}%"
            query = query.filter(
                (func.lower(Proveedor.razon_social).like(termino)) | (Proveedor.ruc.like(f"%{buscar.strip()}%"))
            )
        return query.order_by(Proveedor.id_proveedor.asc()).all()

    def find_by_id(self, id_proveedor: int) -> Optional[Proveedor]:
        return self.db.query(Proveedor).filter(Proveedor.id_proveedor == id_proveedor).first()

    def find_by_ruc(self, ruc: str) -> Optional[Proveedor]:
        return self.db.query(Proveedor).filter(Proveedor.ruc == ruc).first()

    def save(self, proveedor: Proveedor) -> Proveedor:
        self.db.add(proveedor)
        self.db.commit()
        self.db.refresh(proveedor)
        return proveedor
