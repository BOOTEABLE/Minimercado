from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.pago import Pago


class PagoRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_venta(self, id_venta: int) -> list[Pago]:
        stmt = select(Pago).where(Pago.id_venta == id_venta).order_by(Pago.id_pago.asc())
        return list(self.db.scalars(stmt).all())

    def add_all_flush(self, pagos: list[Pago]) -> list[Pago]:
        for pago in pagos:
            self.db.add(pago)
        self.db.flush()
        return pagos