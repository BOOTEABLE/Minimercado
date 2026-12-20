from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional
from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.orden_compra import (
    DetalleOrdenCompra,
    ESTADO_OC_ANULADA,
    ESTADO_OC_ENVIADA,
    ESTADO_OC_PENDIENTE,
    ESTADO_OC_RECIBIDA_PARCIAL,
    ESTADO_OC_RECIBIDA_TOTAL,
    ESTADOS_ORDEN_COMPRA,
    OrdenCompra,
)
from app.models.proveedor_producto import HistorialCostoProveedor
from app.repositories.orden_compra_repository import OrdenCompraRepository
from app.repositories.proveedor_repository import ProveedorRepository
from app.schemas.orden_compra_schema import (
    DetalleOrdenCompraResponse,
    OrdenCompraCreateRequest,
    OrdenCompraEstadoRequest,
    OrdenCompraResponse,
)
from app.services.auditoria_service import AuditoriaService
from app.services.configuracion_service import ConfiguracionService

MAPA_ESTADOS_OC = {e.lower(): e for e in ESTADOS_ORDEN_COMPRA}

TRANSICIONES_VALIDAS = {
    ESTADO_OC_PENDIENTE: {ESTADO_OC_ENVIADA, ESTADO_OC_ANULADA},
    ESTADO_OC_ENVIADA: {ESTADO_OC_RECIBIDA_PARCIAL, ESTADO_OC_RECIBIDA_TOTAL, ESTADO_OC_ANULADA},
    ESTADO_OC_RECIBIDA_PARCIAL: {ESTADO_OC_RECIBIDA_PARCIAL, ESTADO_OC_RECIBIDA_TOTAL},
    ESTADO_OC_RECIBIDA_TOTAL: set(),
    ESTADO_OC_ANULADA: set(),
}


def _q2(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class OrdenCompraService:
    """Lógica de negocio para Órdenes de Compra (RF-02.05)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = OrdenCompraRepository(db)
        self.proveedor_repo = ProveedorRepository(db)
        self.config_service = ConfiguracionService(db)
        self.auditoria = AuditoriaService(db)

    def _construir_respuesta(self, orden: OrdenCompra) -> OrdenCompraResponse:
        config = self.config_service.obtener_configuracion()
        tarifa_general = _q2(Decimal(str(config.iva_tarifa_general)))
        tarifa_cero = _q2(Decimal(str(config.iva_tarifa_cero)))

        detalles_resp: List[DetalleOrdenCompraResponse] = []
        subtotal_general = Decimal("0.00")
        subtotal_cero = Decimal("0.00")
        iva_total = Decimal("0.00")

        for d in orden.detalles:
            precio = _q2(Decimal(str(d.precio_costo)))
            subtotal_linea = _q2(precio * d.cantidad_solicitada)
            iva_prod = _q2(Decimal(str(d.producto.iva_tarifa))) if d.producto else tarifa_general

            if iva_prod > Decimal("0.00"):
                tarifa_aplicada = tarifa_general
                subtotal_general += subtotal_linea
            else:
                tarifa_aplicada = tarifa_cero
                subtotal_cero += subtotal_linea

            iva_linea = _q2(subtotal_linea * tarifa_aplicada / Decimal("100"))
            iva_total += iva_linea

            detalles_resp.append(
                DetalleOrdenCompraResponse(
                    id_detalle_oc=d.id_detalle_oc,
                    id_producto=d.id_producto,
                    producto_sku=d.producto.sku if d.producto else None,
                    producto_nombre=d.producto.nombre if d.producto else None,
                    cantidad_solicitada=d.cantidad_solicitada,
                    precio_costo=precio,
                    iva_tarifa=tarifa_aplicada,
                    subtotal_linea=subtotal_linea,
                    iva_linea=iva_linea,
                    total_linea=_q2(subtotal_linea + iva_linea),
                )
            )

        subtotal = _q2(subtotal_general + subtotal_cero)
        iva_total = _q2(iva_total)
        total = _q2(subtotal + iva_total)

        return OrdenCompraResponse(
            id_orden=orden.id_orden,
            id_proveedor=orden.id_proveedor,
            proveedor_razon_social=orden.proveedor.razon_social if orden.proveedor else None,
            id_usuario=orden.id_usuario,
            secuencial=orden.secuencial,
            estado=orden.estado,
            fecha_emision=orden.fecha_emision,
            subtotal=subtotal,
            subtotal_iva_general=_q2(subtotal_general),
            subtotal_iva_cero=_q2(subtotal_cero),
            iva_total=iva_total,
            total=total,
            detalles=detalles_resp,
        )

    def obtener_por_id(self, id_orden: int) -> OrdenCompraResponse:
        orden = self.repository.find_by_id(id_orden)
        if not orden:
            raise ResourceNotFoundException(f"No existe una orden de compra con ID {id_orden}", "id_orden")
        return self._construir_respuesta(orden)

    @staticmethod
    def _normalizar_estado(estado: str) -> str:
        clave = (estado or "").strip().lower()
        canonico = MAPA_ESTADOS_OC.get(clave)
        if not canonico:
            raise BusinessException(
                f"Estado no válido: '{estado}'. Estados permitidos: {', '.join(ESTADOS_ORDEN_COMPRA)}",
                "estado",
            )
        return canonico

    def listar(
        self,
        id_proveedor: Optional[int] = None,
        estado: Optional[str] = None,
        desde: Optional[datetime] = None,
        hasta: Optional[datetime] = None,
    ) -> List[OrdenCompraResponse]:
        if id_proveedor is not None and not self.proveedor_repo.find_by_id(id_proveedor):
            raise ResourceNotFoundException(
                f"No existe un proveedor con ID {id_proveedor}",
                "id_proveedor",
            )
        estado_canonico = self._normalizar_estado(estado) if estado else None
        if desde and hasta and desde > hasta:
            raise BusinessException("La fecha 'desde' no puede ser posterior a la fecha 'hasta'", "desde")
        ordenes = self.repository.find_by_filters(
            id_proveedor=id_proveedor,
            estado=estado_canonico,
            desde=desde,
            hasta=hasta,
        )
        return [self._construir_respuesta(o) for o in ordenes]

    def cambiar_estado(
        self,
        id_orden: int,
        request: OrdenCompraEstadoRequest,
        id_usuario_actor: int,
    ) -> OrdenCompraResponse:
        orden = self.repository.find_by_id(id_orden)
        if not orden:
            raise ResourceNotFoundException(f"No existe una orden de compra con ID {id_orden}", "id_orden")

        estado_actual = orden.estado
        nuevo_estado = self._normalizar_estado(request.estado)
        permitidos = TRANSICIONES_VALIDAS.get(estado_actual, set())

        if nuevo_estado not in permitidos:
            raise BusinessException(
                f"Transición de estado no permitida: '{estado_actual}' -> '{nuevo_estado}'",
                "estado",
            )

        orden.estado = nuevo_estado
        actualizada = self.repository.save(orden)

        detalle_audit = (
            f"Orden {actualizada.secuencial}: estado '{estado_actual}' -> '{nuevo_estado}'"
        )
        if request.observacion:
            detalle_audit += f" | Observación: {request.observacion.strip()}"

        self.auditoria.registrar_evento(
            id_usuario_actor,
            "COMPRAS",
            "CAMBIAR_ESTADO_ORDEN_COMPRA",
            detalle_audit,
        )
        return self._construir_respuesta(actualizada)

    def crear(self, request: OrdenCompraCreateRequest, id_usuario_actor: int) -> OrdenCompraResponse:
        proveedor = self.proveedor_repo.find_by_id(request.id_proveedor)
        if not proveedor:
            raise ResourceNotFoundException(
                f"No existe un proveedor con ID {request.id_proveedor}",
                "id_proveedor",
            )
        if not proveedor.activo:
            raise BusinessException(
                f"No se pueden crear órdenes de compra para el proveedor inactivo '{proveedor.razon_social}'",
                "id_proveedor",
            )

        if not request.detalles:
            raise BusinessException("La orden de compra debe incluir al menos un producto", "detalles")

        config = self.config_service.obtener_configuracion()
        tarifa_general = _q2(Decimal(str(config.iva_tarifa_general)))
        tarifa_cero = _q2(Decimal(str(config.iva_tarifa_cero)))

        productos_vistos: set[int] = set()
        lineas_preparadas: list[tuple[int, int, Decimal, Decimal]] = []
        subtotal_general = Decimal("0.00")
        subtotal_cero = Decimal("0.00")
        iva_total = Decimal("0.00")

        for item in request.detalles:
            if item.id_producto in productos_vistos:
                raise BusinessException(
                    f"El producto con ID {item.id_producto} está duplicado en el detalle de la orden",
                    "detalles",
                )
            productos_vistos.add(item.id_producto)

            producto = self.repository.find_producto_by_id(item.id_producto)
            if not producto:
                raise ResourceNotFoundException(
                    f"No existe un producto con ID {item.id_producto}",
                    "id_producto",
                )
            if not producto.activo:
                raise BusinessException(
                    f"El producto '{producto.nombre}' está inactivo y no puede incluirse en la orden",
                    "id_producto",
                )

            if item.precio_costo is not None:
                costo_unitario = _q2(Decimal(str(item.precio_costo)))
            else:
                asoc = self.repository.find_asociacion_proveedor_producto(
                    request.id_proveedor, item.id_producto
                )
                if asoc and asoc.activo:
                    costo_unitario = _q2(Decimal(str(asoc.costo_referencia)))
                else:
                    costo_unitario = _q2(Decimal(str(producto.precio_costo)))

            if costo_unitario <= Decimal("0.00"):
                raise BusinessException(
                    f"El costo unitario para el producto '{producto.nombre}' debe ser mayor a cero",
                    "precio_costo",
                )

            subtotal_linea = _q2(costo_unitario * item.cantidad_solicitada)
            iva_prod = _q2(Decimal(str(producto.iva_tarifa)))
            tarifa_aplicada = tarifa_general if iva_prod > Decimal("0.00") else tarifa_cero
            if tarifa_aplicada > Decimal("0.00"):
                subtotal_general += subtotal_linea
            else:
                subtotal_cero += subtotal_linea

            iva_linea = _q2(subtotal_linea * tarifa_aplicada / Decimal("100"))
            iva_total += iva_linea
            lineas_preparadas.append((item.id_producto, item.cantidad_solicitada, costo_unitario, tarifa_aplicada))

        total = _q2(subtotal_general + subtotal_cero + iva_total)
        # Generar secuencial únicamente después de superar todas las validaciones
        secuencial = self.config_service.generar_siguiente_secuencial("ORDEN_COMPRA")
        ahora = datetime.now()

        orden = OrdenCompra(
            id_proveedor=request.id_proveedor,
            id_usuario=id_usuario_actor,
            secuencial=secuencial,
            estado=ESTADO_OC_PENDIENTE,
            total=total,
            fecha_emision=ahora,
        )
        for id_prod, cant, costo, _ in lineas_preparadas:
            orden.detalles.append(
                DetalleOrdenCompra(
                    id_producto=id_prod,
                    cantidad_solicitada=cant,
                    precio_costo=costo,
                )
            )
            self.db.add(
                HistorialCostoProveedor(
                    id_proveedor=request.id_proveedor,
                    id_producto=id_prod,
                    costo_unitario=costo,
                    fecha_registro=ahora,
                    id_usuario=id_usuario_actor,
                    observacion=f"Orden de compra {secuencial}",
                )
            )

        guardada = self.repository.save(orden)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "COMPRAS",
            "CREAR_ORDEN_COMPRA",
            f"Creada orden de compra {guardada.secuencial} para proveedor '{proveedor.razon_social}' "
            f"(ID {proveedor.id_proveedor}) — total=${total}",
        )
        return self._construir_respuesta(guardada)
