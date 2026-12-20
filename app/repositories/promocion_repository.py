from datetime import date
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.promocion import Promocion


class PromocionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def vigentes(self, hoy: date) -> list[Promocion]:
        stmt = select(Promocion).where(Promocion.activa.is_(True), Promocion.fecha_inicio <= hoy, Promocion.fecha_fin >= hoy).order_by(Promocion.id_promocion)
        return list(self.db.scalars(stmt).all())

    def agregar(self, promocion: Promocion) -> Promocion:
        self.db.add(promocion)
        self.db.flush()
        return promocion
