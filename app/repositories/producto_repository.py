from typing import Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.auditoria_log import AuditoriaLog
from app.models.historial_precio_producto import HistorialPrecioProducto
from app.models.producto import Producto


class ProductoRepository:
    """Capa de acceso a datos para ``productos``."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_all(
        self,
        solo_activos: bool = False,
        id_categoria: Optional[int] = None,
        buscar: Optional[str] = None,
    ) -> list[Producto]:
        query = self.db.query(Producto)
        if solo_activos:
            query = query.filter(Producto.activo.is_(True))
        if id_categoria is not None:
            query = query.filter(Producto.id_categoria == id_categoria)
        if buscar:
            termino = f"%{buscar.strip().lower()}%"
            query = query.filter(or_(func.lower(Producto.nombre).like(termino), func.lower(Producto.sku).like(termino), Producto.codigo_barras.like(f"%{buscar.strip()}%")))
        return query.order_by(Producto.nombre.asc(), Producto.id_producto.asc()).all()

    def find_by_id(self, id_producto: int) -> Optional[Producto]:
        return self.db.query(Producto).filter(Producto.id_producto == id_producto).first()

    def find_by_sku(self, sku: str) -> Optional[Producto]:
        return self.db.query(Producto).filter(func.lower(Producto.sku) == sku.lower()).first()

    def find_by_codigo_barras(self, codigo_barras: str) -> Optional[Producto]:
        return self.db.query(Producto).filter(Producto.codigo_barras == codigo_barras).first()

    def next_internal_sequence(self) -> int:
        return int(self.db.query(func.coalesce(func.max(Producto.id_producto), 0)).scalar() or 0) + 1

    def save(self, producto: Producto) -> Producto:
        self.db.add(producto)
        self.db.commit()
        self.db.refresh(producto)
        return producto

    def save_con_cambio_precio(
        self,
        producto: Producto,
        historial: HistorialPrecioProducto,
        auditoria: AuditoriaLog,
    ) -> Producto:
        """Persiste producto, trazabilidad de precio y auditoría en una sola transacción."""
        try:
            self.db.add(producto)
            self.db.add(historial)
            self.db.add(auditoria)
            self.db.commit()
            self.db.refresh(producto)
            return producto
        except Exception:
            self.db.rollback()
            raise
