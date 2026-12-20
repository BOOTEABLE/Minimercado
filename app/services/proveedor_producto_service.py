from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.proveedor_producto import HistorialCostoProveedor, ProveedorProducto
from app.repositories.proveedor_producto_repository import ProveedorProductoRepository
from app.repositories.proveedor_repository import ProveedorRepository
from app.schemas.proveedor_producto_schema import (
    ProveedorProductoRequest,
    ProveedorProductoResponse,
    ProveedorProductoUpdateRequest,
)
from app.services.auditoria_service import AuditoriaService


class ProveedorProductoService:
    """Lógica de negocio para asociación producto-proveedor e historial de costos (RF-02.04, RF-02.08)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = ProveedorProductoRepository(db)
        self.proveedor_repo = ProveedorRepository(db)
        self.auditoria = AuditoriaService(db)

    def _validar_proveedor(self, id_proveedor: int, exigir_activo: bool = False):
        proveedor = self.proveedor_repo.find_by_id(id_proveedor)
        if not proveedor:
            raise ResourceNotFoundException(f"No existe un proveedor con ID {id_proveedor}", "id_proveedor")
        if exigir_activo and not proveedor.activo:
            raise BusinessException(
                f"El proveedor '{proveedor.razon_social}' se encuentra inactivo",
                "id_proveedor",
            )
        return proveedor

    def _validar_producto(self, id_producto: int):
        producto = self.repository.find_producto_by_id(id_producto)
        if not producto:
            raise ResourceNotFoundException(f"No existe un producto con ID {id_producto}", "id_producto")
        return producto

    @staticmethod
    def _to_response(asoc: ProveedorProducto) -> ProveedorProductoResponse:
        return ProveedorProductoResponse(
            id_proveedor_producto=asoc.id_proveedor_producto,
            id_proveedor=asoc.id_proveedor,
            id_producto=asoc.id_producto,
            producto_sku=asoc.producto.sku if asoc.producto else None,
            producto_nombre=asoc.producto.nombre if asoc.producto else None,
            costo_referencia=Decimal(str(asoc.costo_referencia)).quantize(Decimal("0.01")),
            plazo_entrega_dias=asoc.plazo_entrega_dias,
            activo=asoc.activo,
            actualizado_en=asoc.actualizado_en,
        )

    def listar_por_proveedor(self, id_proveedor: int, solo_activos: bool = False) -> List[ProveedorProductoResponse]:
        self._validar_proveedor(id_proveedor)
        asociaciones = self.repository.find_by_proveedor(id_proveedor, solo_activos=solo_activos)
        return [self._to_response(a) for a in asociaciones]

    def asociar(
        self,
        id_proveedor: int,
        request: ProveedorProductoRequest,
        id_usuario_actor: Optional[int],
    ) -> ProveedorProductoResponse:
        proveedor = self._validar_proveedor(id_proveedor, exigir_activo=True)
        producto = self._validar_producto(request.id_producto)

        if self.repository.find_asociacion(id_proveedor, request.id_producto):
            raise BusinessException(
                f"El producto '{producto.nombre}' ya está asociado al proveedor '{proveedor.razon_social}'",
                "id_producto",
            )

        costo = Decimal(str(request.costo_referencia)).quantize(Decimal("0.01"))
        ahora = datetime.now()
        asociacion = ProveedorProducto(
            id_proveedor=id_proveedor,
            id_producto=request.id_producto,
            costo_referencia=costo,
            plazo_entrega_dias=request.plazo_entrega_dias,
            activo=request.activo,
            actualizado_en=ahora,
        )
        guardada = self.repository.save(asociacion)

        self.repository.save_historial(
            HistorialCostoProveedor(
                id_proveedor=id_proveedor,
                id_producto=request.id_producto,
                costo_unitario=costo,
                fecha_registro=ahora,
                id_usuario=id_usuario_actor,
                observacion=request.observacion or "Costo inicial de asociación",
            )
        )

        self.auditoria.registrar_evento(
            id_usuario_actor,
            "PROVEEDORES",
            "ASOCIAR_PRODUCTO_PROVEEDOR",
            f"Asociado producto '{producto.nombre}' (ID {producto.id_producto}) con proveedor "
            f"'{proveedor.razon_social}' (ID {id_proveedor}) — costo={costo}, plazo={request.plazo_entrega_dias}d",
        )
        return self._to_response(guardada)

    def actualizar(
        self,
        id_proveedor: int,
        id_producto: int,
        request: ProveedorProductoUpdateRequest,
        id_usuario_actor: Optional[int],
    ) -> ProveedorProductoResponse:
        proveedor = self._validar_proveedor(id_proveedor)
        producto = self._validar_producto(id_producto)

        asociacion = self.repository.find_asociacion(id_proveedor, id_producto)
        if not asociacion:
            raise ResourceNotFoundException(
                f"No existe asociación entre el proveedor {id_proveedor} y el producto {id_producto}",
                "id_producto",
            )

        costo_anterior = Decimal(str(asociacion.costo_referencia)).quantize(Decimal("0.01"))
        costo_nuevo = Decimal(str(request.costo_referencia)).quantize(Decimal("0.01"))
        ahora = datetime.now()

        asociacion.costo_referencia = costo_nuevo
        asociacion.plazo_entrega_dias = request.plazo_entrega_dias
        asociacion.activo = request.activo
        asociacion.actualizado_en = ahora
        actualizada = self.repository.save(asociacion)

        if costo_nuevo != costo_anterior:
            self.repository.save_historial(
                HistorialCostoProveedor(
                    id_proveedor=id_proveedor,
                    id_producto=id_producto,
                    costo_unitario=costo_nuevo,
                    fecha_registro=ahora,
                    id_usuario=id_usuario_actor,
                    observacion=request.observacion or f"Actualización de costo ({costo_anterior} -> {costo_nuevo})",
                )
            )

        self.auditoria.registrar_evento(
            id_usuario_actor,
            "PROVEEDORES",
            "ACTUALIZAR_PRODUCTO_PROVEEDOR",
            f"Actualizado producto '{producto.nombre}' para proveedor '{proveedor.razon_social}' "
            f"— costo={costo_nuevo}, plazo={request.plazo_entrega_dias}d",
        )
        return self._to_response(actualizada)

    def consultar_historial_costos(
        self,
        id_proveedor: int,
        id_producto: int,
        desde: Optional[datetime] = None,
        hasta: Optional[datetime] = None,
    ) -> List[HistorialCostoProveedor]:
        self._validar_proveedor(id_proveedor)
        self._validar_producto(id_producto)
        return self.repository.find_historial(
            id_producto=id_producto,
            id_proveedor=id_proveedor,
            desde=desde,
            hasta=hasta,
        )

    def consultar_historial_por_producto(
        self,
        id_producto: int,
        id_proveedor: Optional[int] = None,
        desde: Optional[datetime] = None,
        hasta: Optional[datetime] = None,
    ) -> List[HistorialCostoProveedor]:
        self._validar_producto(id_producto)
        return self.repository.find_historial(
            id_producto=id_producto,
            id_proveedor=id_proveedor,
            desde=desde,
            hasta=hasta,
        )
