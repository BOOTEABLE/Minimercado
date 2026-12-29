from collections import defaultdict
from datetime import date
from typing import Optional

from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.repositories.configuracion_repository import ConfiguracionRepository
from app.repositories.inventario_repository import InventarioRepository
from app.schemas.inventario_schema import (
    AlertaInventarioResponse,
    LoteUbicacionResponse,
    StockProductoResponse,
    UbicacionProductoResponse,
)
from app.services.auditoria_service import AuditoriaService


class InventarioService:
    """Consulta de stock, ubicaciones y alertas de inventario (RF-03.01, RF-03.03, RF-03.09)."""

    ESTADOS_PERMITIDOS = {"NORMAL": "Normal", "STOCK BAJO": "Stock Bajo", "STOCK_BAJO": "Stock Bajo", "AGOTADO": "Agotado"}

    def __init__(self, db: Session) -> None:
        self.repository = InventarioRepository(db)
        self.configuracion = ConfiguracionRepository(db)
        self.auditoria = AuditoriaService(db)

    def _obtener_umbrales(self) -> tuple[int, int]:
        config = self.configuracion.find_first()
        if not config:
            raise ResourceNotFoundException("No existe configuración general inicializada", "configuracion")
        return int(config.umbral_stock_bajo_global), int(config.dias_alerta_caducidad)

    @staticmethod
    def _umbral_producto(stock_minimo: int, umbral_global: int) -> int:
        """Determina el umbral efectivo priorizando el stock mínimo propio del producto.

        >>> InventarioService._umbral_producto(5, 10)
        5
        >>> InventarioService._umbral_producto(0, 10)
        10
        """
        return int(stock_minimo) if int(stock_minimo) > 0 else umbral_global

    @staticmethod
    def _estado_stock(stock_actual: int, umbral: int) -> str:
        """Clasifica el estado de stock según el umbral aplicado.

        >>> InventarioService._estado_stock(0, 5)
        'Agotado'
        >>> InventarioService._estado_stock(5, 5)
        'Stock Bajo'
        >>> InventarioService._estado_stock(12, 5)
        'Normal'
        """
        if stock_actual <= 0:
            return "Agotado"
        if stock_actual <= umbral:
            return "Stock Bajo"
        return "Normal"

    def _normalizar_estado(self, estado: Optional[str]) -> Optional[str]:
        if estado is None:
            return None
        resultado = self.ESTADOS_PERMITIDOS.get(estado.strip().upper())
        if not resultado:
            raise BusinessException("Estado inválido. Use: Normal, Stock Bajo o Agotado", "estado")
        return resultado

    def consultar_stock(self, id_categoria: Optional[int] = None, estado: Optional[str] = None, solo_activos: bool = True) -> list[StockProductoResponse]:
        umbral_global, _ = self._obtener_umbrales()
        estado_filtrado = self._normalizar_estado(estado)
        resultados = []
        for producto, categoria in self.repository.find_productos_stock(id_categoria=id_categoria, solo_activos=solo_activos):
            umbral = self._umbral_producto(producto.stock_minimo, umbral_global)
            estado_producto = self._estado_stock(producto.stock_actual, umbral)
            if estado_filtrado and estado_producto != estado_filtrado:
                continue
            resultados.append(StockProductoResponse(
                id_producto=producto.id_producto, sku=producto.sku, nombre=producto.nombre,
                id_categoria=producto.id_categoria, categoria=categoria.nombre, unidad_medida=categoria.unidad_medida,
                stock_actual=producto.stock_actual, stock_minimo=producto.stock_minimo, umbral_aplicado=umbral,
                estado_stock=estado_producto, ubicacion=producto.ubicacion, activo=producto.activo,
            ))
        return resultados

    def consultar_ubicaciones(self, id_categoria: Optional[int] = None, id_producto: Optional[int] = None, solo_activos: bool = True) -> list[UbicacionProductoResponse]:
        if id_producto is not None:
            encontrado = self.repository.find_producto_con_categoria(id_producto)
            if not encontrado:
                raise ResourceNotFoundException(f"No existe un producto con ID {id_producto}", "id_producto")
            productos = [encontrado]
        else:
            productos = self.repository.find_productos_stock(id_categoria=id_categoria, solo_activos=solo_activos)

        lotes_por_producto: dict[int, list[LoteUbicacionResponse]] = defaultdict(list)
        for lote in self.repository.find_lotes_por_productos([producto.id_producto for producto, _ in productos]):
            lotes_por_producto[lote.id_producto].append(LoteUbicacionResponse(
                lote=lote.lote, fecha_caducidad=lote.fecha_caducidad, cantidad_ingresada_stock=lote.cantidad_ingresada_stock,
            ))
        return [UbicacionProductoResponse(
            id_producto=producto.id_producto, sku=producto.sku, nombre=producto.nombre,
            id_categoria=producto.id_categoria, categoria=categoria.nombre, ubicacion=producto.ubicacion,
            lotes=lotes_por_producto[producto.id_producto],
        ) for producto, categoria in productos]

    def actualizar_ubicacion(self, id_producto: int, ubicacion: Optional[str], id_usuario_actor: Optional[int]) -> UbicacionProductoResponse:
        encontrado = self.repository.find_producto_con_categoria(id_producto)
        if not encontrado:
            raise ResourceNotFoundException(f"No existe un producto con ID {id_producto}", "id_producto")
        producto, categoria = encontrado
        producto.ubicacion = ubicacion
        actualizado = self.repository.save_producto(producto)
        self.auditoria.registrar_evento(id_usuario_actor, "INVENTARIO", "ACTUALIZAR_UBICACION", f"Se actualizó la ubicación del producto '{actualizado.nombre}' (ID {actualizado.id_producto}) a '{ubicacion or 'Sin ubicación'}'")
        lotes = self.consultar_ubicaciones(id_producto=actualizado.id_producto, solo_activos=False)[0].lotes
        return UbicacionProductoResponse(
            id_producto=actualizado.id_producto, sku=actualizado.sku, nombre=actualizado.nombre,
            id_categoria=actualizado.id_categoria, categoria=categoria.nombre, ubicacion=actualizado.ubicacion, lotes=lotes,
        )

    def consultar_alertas(self, id_categoria: Optional[int] = None, solo_activos: bool = True) -> list[AlertaInventarioResponse]:
        umbral_global, dias_alerta = self._obtener_umbrales()
        alertas: list[AlertaInventarioResponse] = []
        for producto, categoria in self.repository.find_productos_stock(id_categoria=id_categoria, solo_activos=solo_activos):
            umbral = self._umbral_producto(producto.stock_minimo, umbral_global)
            estado = self._estado_stock(producto.stock_actual, umbral)
            if estado != "Normal":
                tipo = "AGOTADO" if estado == "Agotado" else "STOCK_BAJO"
                alertas.append(AlertaInventarioResponse(
                    tipo=tipo, mensaje=f"Producto {estado.lower()}: stock actual {producto.stock_actual}, umbral {umbral}",
                    id_producto=producto.id_producto, sku=producto.sku, nombre=producto.nombre,
                    id_categoria=producto.id_categoria, categoria=categoria.nombre, ubicacion=producto.ubicacion,
                    stock_actual=producto.stock_actual, umbral_aplicado=umbral,
                ))

        hoy = date.today()
        for detalle, producto, categoria in self.repository.find_lotes_con_caducidad(id_categoria=id_categoria, solo_activos=solo_activos):
            dias = (detalle.fecha_caducidad - hoy).days
            if dias < 0:
                tipo, mensaje = "CADUCADO", f"Lote {detalle.lote} caducó hace {abs(dias)} día(s)"
            elif dias <= dias_alerta:
                tipo, mensaje = "PROXIMO_A_CADUCAR", f"Lote {detalle.lote} caduca en {dias} día(s)"
            else:
                continue
            alertas.append(AlertaInventarioResponse(
                tipo=tipo, mensaje=mensaje, id_producto=producto.id_producto, sku=producto.sku, nombre=producto.nombre,
                id_categoria=producto.id_categoria, categoria=categoria.nombre, ubicacion=producto.ubicacion,
                lote=detalle.lote, fecha_caducidad=detalle.fecha_caducidad, dias_para_caducar=dias,
            ))
        return alertas
