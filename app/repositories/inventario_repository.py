from typing import Optional

from sqlalchemy.orm import Session

from app.models.categoria import Categoria
from app.models.producto import Producto
from app.models.recepcion_compra import DetalleRecepcionCompra


class InventarioRepository:
    """Consultas de inventario que combinan productos, categorías y lotes recibidos."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_productos_stock(self, id_categoria: Optional[int] = None, solo_activos: bool = True) -> list[tuple[Producto, Categoria]]:
        query = self.db.query(Producto, Categoria).join(Categoria, Categoria.id_categoria == Producto.id_categoria)
        if id_categoria is not None:
            query = query.filter(Producto.id_categoria == id_categoria)
        if solo_activos:
            query = query.filter(Producto.activo.is_(True))
        return query.order_by(Producto.nombre.asc(), Producto.id_producto.asc()).all()

    def find_producto_con_categoria(self, id_producto: int) -> Optional[tuple[Producto, Categoria]]:
        return (
            self.db.query(Producto, Categoria)
            .join(Categoria, Categoria.id_categoria == Producto.id_categoria)
            .filter(Producto.id_producto == id_producto)
            .first()
        )

    def find_lotes_por_productos(self, ids_producto: list[int]) -> list[DetalleRecepcionCompra]:
        if not ids_producto:
            return []
        return (
            self.db.query(DetalleRecepcionCompra)
            .filter(DetalleRecepcionCompra.id_producto.in_(ids_producto))
            .order_by(DetalleRecepcionCompra.fecha_caducidad.asc().nullslast(), DetalleRecepcionCompra.id_detalle_recepcion.asc())
            .all()
        )

    def find_lotes_con_caducidad(self, id_categoria: Optional[int] = None, solo_activos: bool = True) -> list[tuple[DetalleRecepcionCompra, Producto, Categoria]]:
        query = (
            self.db.query(DetalleRecepcionCompra, Producto, Categoria)
            .join(Producto, Producto.id_producto == DetalleRecepcionCompra.id_producto)
            .join(Categoria, Categoria.id_categoria == Producto.id_categoria)
            .filter(DetalleRecepcionCompra.fecha_caducidad.is_not(None))
        )
        if id_categoria is not None:
            query = query.filter(Producto.id_categoria == id_categoria)
        if solo_activos:
            query = query.filter(Producto.activo.is_(True))
        return query.order_by(DetalleRecepcionCompra.fecha_caducidad.asc(), DetalleRecepcionCompra.id_detalle_recepcion.asc()).all()

    def save_producto(self, producto: Producto) -> Producto:
        self.db.add(producto)
        self.db.commit()
        self.db.refresh(producto)
        return producto
