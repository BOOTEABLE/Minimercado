from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import ResourceNotFoundException
from app.models.venta import Venta
from app.repositories.venta_repository import VentaRepository
from app.services.ventas.ports import InventarioPort
from app.services.ventas.ventas_service import VentasService


class VentaService:
    """Fachada del módulo Venta con acceso por ID y confirmación de venta."""

    def __init__(self, db: Session, inventario: InventarioPort | None = None) -> None:
        self.db = db
        self.repository = VentaRepository(db)
        self.ventas = VentasService(db, inventario=inventario)

    def obtener_por_id(self, id_venta: int) -> Venta:
        venta = self.repository.obtener_por_id(id_venta)
        if venta is None:
            raise ResourceNotFoundException(f"Venta {id_venta} no encontrada", "id_venta")
        return venta

    def confirmar_venta(self, id_usuario: int, payload) -> Venta:
        lineas = [linea.model_dump() if hasattr(linea, "model_dump") else dict(linea) for linea in payload.lineas]
        descuento = payload.descuento_total
        if hasattr(descuento, "model_dump"):
            descuento = descuento.model_dump()
        return self.ventas.confirmar_venta(id_usuario, lineas, payload.id_cliente, descuento)
