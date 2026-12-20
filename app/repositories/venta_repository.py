from sqlalchemy.orm import Session
from app.models.venta import Venta, DetalleVenta


class VentaRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def obtener(self, id_venta: int) -> Venta | None:
        return self.db.get(Venta, id_venta)

    def agregar(self, venta: Venta) -> None:
        self.db.add(venta)
        self.db.flush()

    def agregar_detalle(self, detalle: DetalleVenta) -> None:
        self.db.add(detalle)
        self.db.flush()
