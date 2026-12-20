from typing import Optional

from sqlalchemy.orm import Session

from app.models.categoria import Categoria
from app.models.historial_precio_producto import HistorialPrecioProducto
from app.models.producto import Producto
from app.models.recepcion_compra import DetalleRecepcionCompra, RecepcionCompra


class EtiquetaRepository:
    """Consultas de datos de catálogo para impresión y reimpresión de etiquetas."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_productos_con_categoria(self, ids_producto: list[int]) -> list[tuple[Producto, Categoria]]:
        if not ids_producto:
            return []
        return (
            self.db.query(Producto, Categoria)
            .join(Categoria, Categoria.id_categoria == Producto.id_categoria)
            .filter(Producto.id_producto.in_(ids_producto))
            .all()
        )

    def find_detalles_recepcion(self, id_recepcion: int) -> list[tuple[DetalleRecepcionCompra, Producto, Categoria, RecepcionCompra]]:
        return (
            self.db.query(DetalleRecepcionCompra, Producto, Categoria, RecepcionCompra)
            .join(Producto, Producto.id_producto == DetalleRecepcionCompra.id_producto)
            .join(Categoria, Categoria.id_categoria == Producto.id_categoria)
            .join(RecepcionCompra, RecepcionCompra.id_recepcion == DetalleRecepcionCompra.id_recepcion)
            .filter(DetalleRecepcionCompra.id_recepcion == id_recepcion)
            .order_by(DetalleRecepcionCompra.id_detalle_recepcion.asc())
            .all()
        )

    def existe_recepcion(self, id_recepcion: int) -> bool:
        return self.db.query(RecepcionCompra.id_recepcion).filter(RecepcionCompra.id_recepcion == id_recepcion).first() is not None

    def find_historial_precios(self, limite: int, solo_disponibles: bool, id_producto: Optional[int] = None) -> list[tuple[HistorialPrecioProducto, Producto, Categoria]]:
        query = (
            self.db.query(HistorialPrecioProducto, Producto, Categoria)
            .join(Producto, Producto.id_producto == HistorialPrecioProducto.id_producto)
            .join(Categoria, Categoria.id_categoria == Producto.id_categoria)
        )
        if solo_disponibles:
            query = query.filter(HistorialPrecioProducto.disponible_reimpresion.is_(True))
        if id_producto is not None:
            query = query.filter(HistorialPrecioProducto.id_producto == id_producto)
        return query.order_by(HistorialPrecioProducto.fecha_hora.desc(), HistorialPrecioProducto.id_historial_precio.desc()).limit(limite).all()
