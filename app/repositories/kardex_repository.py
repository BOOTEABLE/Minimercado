from typing import Optional

from sqlalchemy.orm import Session

from app.models.auditoria_log import AuditoriaLog
from app.models.movimiento_kardex import MovimientoKardex
from app.models.producto import Producto


class KardexRepository:
    """Persistencia transaccional de stock, movimientos Kardex y su auditoría."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_producto_for_update(self, id_producto: int) -> Optional[Producto]:
        return (
            self.db.query(Producto)
            .filter(Producto.id_producto == id_producto)
            .with_for_update()
            .first()
        )

    def find_movimientos_por_producto(self, id_producto: int) -> list[MovimientoKardex]:
        return (
            self.db.query(MovimientoKardex)
            .filter(MovimientoKardex.id_producto == id_producto)
            .order_by(MovimientoKardex.fecha_hora.desc(), MovimientoKardex.id_movimiento.desc())
            .all()
        )

    def guardar_movimiento_atomico(self, producto: Producto, movimiento: MovimientoKardex, auditoria: AuditoriaLog) -> MovimientoKardex:
        try:
            self.db.add(producto)
            self.db.add(movimiento)
            self.db.add(auditoria)
            self.db.commit()
            self.db.refresh(movimiento)
            return movimiento
        except Exception:
            self.db.rollback()
            raise
