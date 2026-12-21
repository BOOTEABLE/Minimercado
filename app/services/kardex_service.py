from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.auditoria_log import AuditoriaLog
from app.models.movimiento_kardex import MovimientoKardex
from app.repositories.kardex_repository import KardexRepository
from app.schemas.kardex_schema import AjusteInventarioRequest, MovimientoKardexRequest, TomaFisicaRequest, TomaFisicaResponse


class KardexService:
    """Movimientos de inventario con saldo no negativo y transacción ACID (RF-03.02, RF-03.04 a RF-03.06)."""

    TIPOS_ENTRADA = {"ENTRADA", "AJUSTE_ENTRADA", "ENTRADA_COMPRA"}
    TIPOS_SALIDA = {"SALIDA", "AJUSTE_SALIDA", "SALIDA_VENTA"}

    def __init__(self, db: Session) -> None:
        self.repository = KardexRepository(db)

    @staticmethod
    def _auditoria(id_usuario: int, accion: str, detalle: str) -> AuditoriaLog:
        return AuditoriaLog(id_usuario=id_usuario, modulo="INVENTARIO", accion=accion, detalle=detalle, fecha_hora=datetime.now())

    @staticmethod
    def _respuesta_toma(producto, cantidad_fisica: int) -> TomaFisicaResponse:
        diferencia = cantidad_fisica - producto.stock_actual
        tipo = "AJUSTE_ENTRADA" if diferencia > 0 else "AJUSTE_SALIDA" if diferencia < 0 else None
        return TomaFisicaResponse(
            id_producto=producto.id_producto, sku=producto.sku, nombre=producto.nombre,
            stock_sistema=producto.stock_actual, stock_fisico=cantidad_fisica, diferencia=diferencia,
            tipo_ajuste_sugerido=tipo, requiere_ajuste=diferencia != 0,
        )

    def _producto_o_error(self, id_producto: int):
        producto = self.repository.find_producto_for_update(id_producto)
        if not producto:
            raise ResourceNotFoundException(f"No existe un producto con ID {id_producto}", "id_producto")
        if not producto.activo:
            raise BusinessException("No se pueden registrar movimientos para un producto inactivo", "id_producto")
        return producto

    def _registrar_movimiento(self, id_producto: int, tipo: str, cantidad: int, motivo: str, id_usuario_actor: int) -> MovimientoKardex:
        producto = self._producto_o_error(id_producto)
        tipo_normalizado = tipo.strip().upper()
        if tipo_normalizado in self.TIPOS_ENTRADA:
            variacion = cantidad
        elif tipo_normalizado in self.TIPOS_SALIDA:
            variacion = -cantidad
        else:
            raise BusinessException("Tipo de movimiento inválido", "tipo")

        saldo_anterior = int(producto.stock_actual)
        saldo_resultante = saldo_anterior + variacion
        if saldo_resultante < 0:
            raise BusinessException(
                f"Stock insuficiente: saldo actual {saldo_anterior}, salida solicitada {cantidad}",
                "cantidad",
            )

        producto.stock_actual = saldo_resultante
        movimiento = MovimientoKardex(
            id_producto=producto.id_producto, id_usuario=id_usuario_actor, tipo=tipo_normalizado,
            cantidad=cantidad, saldo_anterior=saldo_anterior, saldo_resultante=saldo_resultante,
            motivo=motivo, fecha_hora=datetime.now(),
        )
        auditoria = self._auditoria(
            id_usuario_actor, f"{tipo_normalizado}_STOCK",
            f"Producto {producto.id_producto}: {saldo_anterior} -> {saldo_resultante}; cantidad {cantidad}; motivo: {motivo}",
        )
        return self.repository.guardar_movimiento_atomico(producto, movimiento, auditoria)

    def registrar_movimiento(self, request: MovimientoKardexRequest, id_usuario_actor: int) -> MovimientoKardex:
        return self._registrar_movimiento(request.id_producto, request.tipo, request.cantidad, request.motivo, id_usuario_actor)

    def listar_movimientos(self, id_producto: int) -> list[MovimientoKardex]:
        producto = self.repository.find_producto_for_update(id_producto)
        if not producto:
            raise ResourceNotFoundException(f"No existe un producto con ID {id_producto}", "id_producto")
        return self.repository.find_movimientos_por_producto(id_producto)

    def toma_fisica(self, request: TomaFisicaRequest) -> TomaFisicaResponse:
        producto = self._producto_o_error(request.id_producto)
        return self._respuesta_toma(producto, request.cantidad_fisica)

    def ajustar_por_toma_fisica(self, request: AjusteInventarioRequest, id_usuario_actor: int) -> MovimientoKardex:
        producto = self._producto_o_error(request.id_producto)
        diferencia = request.cantidad_fisica - producto.stock_actual
        if diferencia == 0:
            raise BusinessException("El conteo físico coincide con el stock del sistema; no requiere ajuste", "cantidad_fisica")
        tipo = "AJUSTE_ENTRADA" if diferencia > 0 else "AJUSTE_SALIDA"
        motivo = f"Toma física: {request.motivo}"
        return self._registrar_movimiento(producto.id_producto, tipo, abs(diferencia), motivo, id_usuario_actor)
