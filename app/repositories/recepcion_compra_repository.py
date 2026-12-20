from typing import Dict, List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.movimiento_kardex import MovimientoKardex
from app.models.recepcion_compra import DetalleRecepcionCompra, RecepcionCompra


class RecepcionCompraRepository:
    """Capa de acceso a datos para recepciones de compra y movimientos Kardex."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_by_id(self, id_recepcion: int) -> Optional[RecepcionCompra]:
        return (
            self.db.query(RecepcionCompra)
            .filter(RecepcionCompra.id_recepcion == id_recepcion)
            .first()
        )

    def find_all(self, id_orden: Optional[int] = None) -> List[RecepcionCompra]:
        query = self.db.query(RecepcionCompra)
        if id_orden is not None:
            query = query.filter(RecepcionCompra.id_orden == id_orden)
        return query.order_by(
            RecepcionCompra.fecha_recepcion.desc(),
            RecepcionCompra.id_recepcion.desc(),
        ).all()

    def sum_ingresado_por_orden(self, id_orden: int) -> Dict[int, int]:
        rows = (
            self.db.query(
                DetalleRecepcionCompra.id_producto,
                func.coalesce(func.sum(DetalleRecepcionCompra.cantidad_ingresada_stock), 0),
            )
            .join(RecepcionCompra, RecepcionCompra.id_recepcion == DetalleRecepcionCompra.id_recepcion)
            .filter(RecepcionCompra.id_orden == id_orden)
            .group_by(DetalleRecepcionCompra.id_producto)
            .all()
        )
        return {int(id_prod): int(total) for id_prod, total in rows}

    def find_kardex_by_producto(self, id_producto: int) -> List[MovimientoKardex]:
        return (
            self.db.query(MovimientoKardex)
            .filter(MovimientoKardex.id_producto == id_producto)
            .order_by(MovimientoKardex.fecha_hora.desc(), MovimientoKardex.id_movimiento.desc())
            .all()
        )
