from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.cliente import Cliente


class ClienteRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, id_cliente: int) -> Optional[Cliente]:
        return self.db.query(Cliente).filter(Cliente.id_cliente == id_cliente).first()

    def get_by_identificacion(self, identificacion: str) -> Optional[Cliente]:
        return self.db.query(Cliente).filter(Cliente.identificacion == identificacion).first()

    def list_all(self, filtro: str | None = None) -> List[Cliente]:
        q = self.db.query(Cliente)
        if filtro and filtro.strip():
            patron = f"%{filtro.strip()}%"
            q = q.filter(
                Cliente.nombres.ilike(patron) | Cliente.identificacion.ilike(patron)
            )
        return q.order_by(Cliente.nombres.asc()).all()

    def save(self, cliente: Cliente) -> Cliente:
        self.db.add(cliente)
        self.db.commit()
        self.db.refresh(cliente)
        return cliente