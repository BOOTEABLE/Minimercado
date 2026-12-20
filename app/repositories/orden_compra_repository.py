from typing import Optional
from sqlalchemy.orm import Session

from app.models.orden_compra import OrdenCompra
from app.models.producto import Producto
from app.models.proveedor_producto import ProveedorProducto


class OrdenCompraRepository:
    """Capa de acceso a datos para 'ordenes_compra' y 'detalle_orden_compra'."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_by_id(self, id_orden: int) -> Optional[OrdenCompra]:
        return self.db.query(OrdenCompra).filter(OrdenCompra.id_orden == id_orden).first()

    def find_by_secuencial(self, secuencial: str) -> Optional[OrdenCompra]:
        return self.db.query(OrdenCompra).filter(OrdenCompra.secuencial == secuencial).first()

    def find_producto_by_id(self, id_producto: int) -> Optional[Producto]:
        return self.db.query(Producto).filter(Producto.id_producto == id_producto).first()

    def find_asociacion_proveedor_producto(
        self, id_proveedor: int, id_producto: int
    ) -> Optional[ProveedorProducto]:
        return (
            self.db.query(ProveedorProducto)
            .filter(
                ProveedorProducto.id_proveedor == id_proveedor,
                ProveedorProducto.id_producto == id_producto,
            )
            .first()
        )

    def save(self, orden: OrdenCompra) -> OrdenCompra:
        self.db.add(orden)
        self.db.commit()
        self.db.refresh(orden)
        return orden
