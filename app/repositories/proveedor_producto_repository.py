from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.producto import Producto
from app.models.proveedor_producto import HistorialCostoProveedor, ProveedorProducto


class ProveedorProductoRepository:
    """Capa de acceso a datos para asociaciones producto-proveedor e historial de costos."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_producto_by_id(self, id_producto: int) -> Optional[Producto]:
        return self.db.query(Producto).filter(Producto.id_producto == id_producto).first()

    def find_by_proveedor(self, id_proveedor: int, solo_activos: bool = False) -> List[ProveedorProducto]:
        query = self.db.query(ProveedorProducto).filter(ProveedorProducto.id_proveedor == id_proveedor)
        if solo_activos:
            query = query.filter(ProveedorProducto.activo.is_(True))
        return query.order_by(ProveedorProducto.id_proveedor_producto.asc()).all()

    def find_asociacion(self, id_proveedor: int, id_producto: int) -> Optional[ProveedorProducto]:
        return (
            self.db.query(ProveedorProducto)
            .filter(
                ProveedorProducto.id_proveedor == id_proveedor,
                ProveedorProducto.id_producto == id_producto,
            )
            .first()
        )

    def save(self, asociacion: ProveedorProducto) -> ProveedorProducto:
        self.db.add(asociacion)
        self.db.commit()
        self.db.refresh(asociacion)
        return asociacion

    def save_historial(self, registro: HistorialCostoProveedor) -> HistorialCostoProveedor:
        self.db.add(registro)
        self.db.commit()
        self.db.refresh(registro)
        return registro

    def find_historial(
        self,
        id_producto: int,
        id_proveedor: Optional[int] = None,
        desde: Optional[datetime] = None,
        hasta: Optional[datetime] = None,
    ) -> List[HistorialCostoProveedor]:
        query = self.db.query(HistorialCostoProveedor).filter(HistorialCostoProveedor.id_producto == id_producto)
        if id_proveedor is not None:
            query = query.filter(HistorialCostoProveedor.id_proveedor == id_proveedor)
        if desde is not None:
            query = query.filter(HistorialCostoProveedor.fecha_registro >= desde)
        if hasta is not None:
            query = query.filter(HistorialCostoProveedor.fecha_registro <= hasta)
        return query.order_by(
            HistorialCostoProveedor.fecha_registro.asc(),
            HistorialCostoProveedor.id_historial_costo.asc(),
        ).all()
