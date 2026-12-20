from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.movimiento_kardex import MovimientoKardex
from app.models.orden_compra import (
    ESTADO_OC_ENVIADA,
    ESTADO_OC_RECIBIDA_PARCIAL,
    ESTADO_OC_RECIBIDA_TOTAL,
)
from app.models.recepcion_compra import (
    DISCREPANCIA_DANADO,
    DISCREPANCIA_FALTANTE,
    DISCREPANCIA_SOBRANTE,
    DetalleRecepcionCompra,
    RecepcionCompra,
    TIPOS_DISCREPANCIA,
)
from app.repositories.orden_compra_repository import OrdenCompraRepository
from app.repositories.recepcion_compra_repository import RecepcionCompraRepository
from app.schemas.recepcion_compra_schema import (
    DetalleRecepcionResponse,
    MovimientoKardexResponse,
    RecepcionCompraCreateRequest,
    RecepcionCompraResponse,
)
from app.services.auditoria_service import AuditoriaService

MAPA_DISCREPANCIAS = {d.lower(): d for d in TIPOS_DISCREPANCIA}
ESTADOS_RECIBIBLES = {ESTADO_OC_ENVIADA, ESTADO_OC_RECIBIDA_PARCIAL}


class RecepcionCompraService:
    """Lógica de negocio para recepción de mercancía, lotes, discrepancias y Kardex (RF-03.07, RF-03.08)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = RecepcionCompraRepository(db)
        self.orden_repo = OrdenCompraRepository(db)
        self.auditoria = AuditoriaService(db)

    @staticmethod
    def _normalizar_discrepancia(tipo: Optional[str]) -> Optional[str]:
        if tipo is None or not tipo.strip():
            return None
        clave = tipo.strip().lower()
        canonico = MAPA_DISCREPANCIAS.get(clave)
        if not canonico:
            raise BusinessException(
                f"Tipo de discrepancia no válido: '{tipo}'. Permitidos: {', '.join(TIPOS_DISCREPANCIA)}",
                "tipo_discrepancia",
            )
        return canonico

    @staticmethod
    def _to_response(recepcion: RecepcionCompra) -> RecepcionCompraResponse:
        detalles = [
            DetalleRecepcionResponse(
                id_detalle_recepcion=d.id_detalle_recepcion,
                id_producto=d.id_producto,
                producto_sku=d.producto.sku if d.producto else None,
                producto_nombre=d.producto.nombre if d.producto else None,
                lote=d.lote,
                fecha_caducidad=d.fecha_caducidad,
                cantidad_esperada=d.cantidad_esperada,
                cantidad_recibida=d.cantidad_recibida,
                cantidad_ingresada_stock=d.cantidad_ingresada_stock,
                precio_costo=Decimal(str(d.precio_costo)).quantize(Decimal("0.01")),
                tipo_discrepancia=d.tipo_discrepancia,
                cantidad_discrepancia=d.cantidad_discrepancia,
                observacion_discrepancia=d.observacion_discrepancia,
            )
            for d in recepcion.detalles
        ]
        return RecepcionCompraResponse(
            id_recepcion=recepcion.id_recepcion,
            id_orden=recepcion.id_orden,
            orden_secuencial=recepcion.orden.secuencial if recepcion.orden else None,
            estado_orden_actualizado=recepcion.orden.estado if recepcion.orden else None,
            id_usuario=recepcion.id_usuario,
            numero_factura=recepcion.numero_factura,
            observaciones=recepcion.observaciones,
            fecha_recepcion=recepcion.fecha_recepcion,
            detalles=detalles,
        )

    def listar(self, id_orden: Optional[int] = None) -> List[RecepcionCompraResponse]:
        if id_orden is not None and not self.orden_repo.find_by_id(id_orden):
            raise ResourceNotFoundException(f"No existe una orden de compra con ID {id_orden}", "id_orden")
        return [self._to_response(r) for r in self.repository.find_all(id_orden=id_orden)]

    def obtener_por_id(self, id_recepcion: int) -> RecepcionCompraResponse:
        recepcion = self.repository.find_by_id(id_recepcion)
        if not recepcion:
            raise ResourceNotFoundException(
                f"No existe una recepción de compra con ID {id_recepcion}",
                "id_recepcion",
            )
        return self._to_response(recepcion)

    def listar_kardex_producto(self, id_producto: int) -> List[MovimientoKardexResponse]:
        producto = self.orden_repo.find_producto_by_id(id_producto)
        if not producto:
            raise ResourceNotFoundException(f"No existe un producto con ID {id_producto}", "id_producto")
        movs = self.repository.find_kardex_by_producto(id_producto)
        return [MovimientoKardexResponse.model_validate(m) for m in movs]

    def registrar(self, request: RecepcionCompraCreateRequest, id_usuario_actor: int) -> RecepcionCompraResponse:
        orden = self.orden_repo.find_by_id(request.id_orden)
        if not orden:
            raise ResourceNotFoundException(
                f"No existe una orden de compra con ID {request.id_orden}",
                "id_orden",
            )

        if orden.estado not in ESTADOS_RECIBIBLES:
            raise BusinessException(
                f"No se puede recibir mercancía para la orden {orden.secuencial} en estado '{orden.estado}'. "
                f"Debe estar en estado 'Enviada' o 'Recibida parcialmente'.",
                "estado",
            )

        numero_factura = request.numero_factura.strip()
        if not numero_factura:
            raise BusinessException("El número de factura es obligatorio", "numero_factura")

        lineas_oc = {d.id_producto: d for d in orden.detalles}
        acumulado_previo: Dict[int, int] = self.repository.sum_ingresado_por_orden(orden.id_orden)
        acumulado_actual = dict(acumulado_previo)

        productos_vistos: set[int] = set()
        ahora = datetime.now()
        recepcion = RecepcionCompra(
            id_orden=orden.id_orden,
            id_usuario=id_usuario_actor,
            numero_factura=numero_factura,
            observaciones=request.observaciones.strip() if request.observaciones else None,
            fecha_recepcion=ahora,
        )

        discrepancias_resumen: List[str] = []
        movimientos_kardex: List[MovimientoKardex] = []

        try:
            for item in request.detalles:
                if item.id_producto in productos_vistos:
                    raise BusinessException(
                        f"El producto con ID {item.id_producto} está duplicado en la recepción",
                        "detalles",
                    )
                productos_vistos.add(item.id_producto)

                linea_oc = lineas_oc.get(item.id_producto)
                if not linea_oc:
                    raise BusinessException(
                        f"El producto con ID {item.id_producto} no pertenece a la orden {orden.secuencial}",
                        "id_producto",
                    )

                lote = item.lote.strip()
                if not lote:
                    raise BusinessException("El código de lote es obligatorio", "lote")

                ya_ingresado = acumulado_previo.get(item.id_producto, 0)
                cantidad_esperada = max(linea_oc.cantidad_solicitada - ya_ingresado, 0)
                tipo_disc = self._normalizar_discrepancia(item.tipo_discrepancia)
                cant_disc = item.cantidad_discrepancia or 0

                if tipo_disc == DISCREPANCIA_DANADO:
                    if item.cantidad_discrepancia is None or cant_disc <= 0:
                        raise BusinessException(
                            "Para 'Producto dañado' debe indicar una cantidad_discrepancia mayor a cero",
                            "cantidad_discrepancia",
                        )
                    if cant_disc > item.cantidad_recibida:
                        raise BusinessException(
                            "La cantidad dañada no puede superar la cantidad recibida",
                            "cantidad_discrepancia",
                        )
                    cantidad_ingresada = item.cantidad_recibida - cant_disc
                elif tipo_disc == DISCREPANCIA_FALTANTE:
                    if item.cantidad_discrepancia is None:
                        cant_disc = max(cantidad_esperada - item.cantidad_recibida, 0)
                    cantidad_ingresada = item.cantidad_recibida
                elif tipo_disc == DISCREPANCIA_SOBRANTE:
                    if item.cantidad_discrepancia is None:
                        cant_disc = max(item.cantidad_recibida - cantidad_esperada, 0)
                    cantidad_ingresada = item.cantidad_recibida
                else:
                    if item.cantidad_recibida > cantidad_esperada:
                        tipo_disc = DISCREPANCIA_SOBRANTE
                        cant_disc = item.cantidad_recibida - cantidad_esperada
                    else:
                        cant_disc = 0
                    cantidad_ingresada = item.cantidad_recibida

                if tipo_disc:
                    discrepancias_resumen.append(
                        f"prod={item.id_producto}:{tipo_disc}({cant_disc})"
                    )

                detalle_rec = DetalleRecepcionCompra(
                    id_producto=item.id_producto,
                    lote=lote,
                    fecha_caducidad=item.fecha_caducidad,
                    cantidad_esperada=cantidad_esperada,
                    cantidad_recibida=item.cantidad_recibida,
                    cantidad_ingresada_stock=cantidad_ingresada,
                    precio_costo=Decimal(str(linea_oc.precio_costo)).quantize(Decimal("0.01")),
                    tipo_discrepancia=tipo_disc,
                    cantidad_discrepancia=cant_disc,
                    observacion_discrepancia=(
                        item.observacion_discrepancia.strip()
                        if item.observacion_discrepancia
                        else None
                    ),
                )
                recepcion.detalles.append(detalle_rec)

                # Incrementar stock y registrar Kardex únicamente con unidades en buen estado
                if cantidad_ingresada > 0:
                    producto = self.orden_repo.find_producto_by_id(item.id_producto)
                    if not producto:
                        raise ResourceNotFoundException(
                            f"No existe un producto con ID {item.id_producto}",
                            "id_producto",
                        )
                    saldo_anterior = producto.stock_actual or 0
                    producto.stock_actual = saldo_anterior + cantidad_ingresada
                    acumulado_actual[item.id_producto] = (
                        acumulado_actual.get(item.id_producto, 0) + cantidad_ingresada
                    )

                    motivo = f"Recepción {orden.secuencial} | Factura {numero_factura} | Lote {lote}"
                    if tipo_disc:
                        motivo += f" | {tipo_disc}: {cant_disc}"

                    movimientos_kardex.append(
                        MovimientoKardex(
                            id_producto=producto.id_producto,
                            id_usuario=id_usuario_actor,
                            tipo="ENTRADA_COMPRA",
                            cantidad=cantidad_ingresada,
                            saldo_anterior=saldo_anterior,
                            saldo_resultante=producto.stock_actual,
                            motivo=motivo[:200],
                            fecha_hora=ahora,
                        )
                    )

            # Determinar nuevo estado de la orden de compra
            completa = all(
                acumulado_actual.get(d.id_producto, 0) >= d.cantidad_solicitada
                for d in orden.detalles
            )
            algun_ingreso = any(v > 0 for v in acumulado_actual.values())

            estado_anterior = orden.estado
            if completa:
                orden.estado = ESTADO_OC_RECIBIDA_TOTAL
            elif algun_ingreso:
                orden.estado = ESTADO_OC_RECIBIDA_PARCIAL

            self.db.add(recepcion)
            for mov in movimientos_kardex:
                self.db.add(mov)
            self.db.commit()
            self.db.refresh(recepcion)
        except Exception:
            self.db.rollback()
            raise

        detalle_audit = (
            f"Recepción #{recepcion.id_recepcion} contra {orden.secuencial} "
            f"(Factura {numero_factura}) | Estado orden: '{estado_anterior}' -> '{orden.estado}'"
        )
        if discrepancias_resumen:
            detalle_audit += f" | Discrepancias: {', '.join(discrepancias_resumen)}"

        self.auditoria.registrar_evento(
            id_usuario_actor,
            "COMPRAS",
            "REGISTRAR_RECEPCION_COMPRA",
            detalle_audit,
        )
        return self._to_response(recepcion)
