"""Compatibilidad con el nombre plural anterior del router de ventas."""

from app.controllers.venta_controller import (
    buscar_producto,
    comprobante,
    confirmar_venta,
    get_inventario_port,
    get_pago_port,
    router,
)

__all__ = [
    "buscar_producto",
    "comprobante",
    "confirmar_venta",
    "get_inventario_port",
    "get_pago_port",
    "router",
]
