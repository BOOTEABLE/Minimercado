from typing import Optional
from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.producto import Producto
from app.models.auditoria_log import AuditoriaLog
from app.models.historial_precio_producto import HistorialPrecioProducto
from app.repositories.categoria_repository import CategoriaRepository
from app.repositories.producto_repository import ProductoRepository
from app.schemas.producto_schema import ProductoRequest, ProductoUpdateRequest
from app.services.auditoria_service import AuditoriaService


class ProductoService:
    """Lógica de catálogo de productos, unicidad y EAN-13 (RF-01.06 a RF-01.08, RF-03.11)."""

    PREFIJO_INTERNO = "200"

    def __init__(self, db: Session) -> None:
        self.repository = ProductoRepository(db)
        self.categorias = CategoriaRepository(db)
        self.auditoria = AuditoriaService(db)

    @staticmethod
    def calcular_digito_verificador(base_ean12: str) -> str:
        """Calcula el dígito verificador módulo 10 para una base EAN-13 de 12 dígitos.

        >>> ProductoService.calcular_digito_verificador("200000000001")
        '5'
        >>> ProductoService.calcular_digito_verificador("786100012345")
        '7'
        >>> ProductoService.calcular_digito_verificador("123")
        Traceback (most recent call last):
            ...
        ValueError: La base EAN debe contener 12 dígitos
        """
        if len(base_ean12) != 12 or not base_ean12.isdigit():
            raise ValueError("La base EAN debe contener 12 dígitos")
        total = sum(int(digito) * (1 if indice % 2 == 0 else 3) for indice, digito in enumerate(base_ean12))
        return str((10 - total % 10) % 10)

    @classmethod
    def es_ean13_valido(cls, codigo_barras: str) -> bool:
        """Valida longitud numérica y dígito verificador de un código EAN-13.

        >>> ProductoService.es_ean13_valido("2000000000015")
        True
        >>> ProductoService.es_ean13_valido("2000000000019")
        False
        >>> ProductoService.es_ean13_valido("ABC")
        False
        """
        return len(codigo_barras) == 13 and codigo_barras.isdigit() and cls.calcular_digito_verificador(codigo_barras[:12]) == codigo_barras[-1]

    def generar_codigo_barras_interno(self) -> str:
        secuencia = self.repository.next_internal_sequence()
        while True:
            base = f"{self.PREFIJO_INTERNO}{secuencia:09d}"
            codigo = base + self.calcular_digito_verificador(base)
            if not self.repository.find_by_codigo_barras(codigo):
                return codigo
            secuencia += 1

    def listar(self, solo_activos: bool = False, id_categoria: Optional[int] = None, buscar: Optional[str] = None) -> list[Producto]:
        return self.repository.find_all(solo_activos=solo_activos, id_categoria=id_categoria, buscar=buscar)

    def obtener_por_id(self, id_producto: int) -> Producto:
        producto = self.repository.find_by_id(id_producto)
        if not producto:
            raise ResourceNotFoundException(f"No existe un producto con ID {id_producto}", "id_producto")
        return producto

    def _validar_categoria_activa(self, id_categoria: int) -> None:
        categoria = self.categorias.find_by_id(id_categoria)
        if not categoria:
            raise BusinessException(f"No existe una categoría con ID {id_categoria}", "id_categoria")
        if not categoria.activo:
            raise BusinessException("No puede asociar un producto a una categoría inactiva", "id_categoria")

    def _resolver_codigo_barras(self, codigo_barras: Optional[str], generar_codigo_interno: bool, id_producto_actual: Optional[int] = None) -> str:
        codigo = self.generar_codigo_barras_interno() if generar_codigo_interno or not codigo_barras else codigo_barras
        if not self.es_ean13_valido(codigo):
            raise BusinessException("El código de barras debe ser un EAN-13 válido con dígito verificador", "codigo_barras")
        existente = self.repository.find_by_codigo_barras(codigo)
        if existente and existente.id_producto != id_producto_actual:
            raise BusinessException(f"Ya existe un producto registrado con el código de barras: {codigo}", "codigo_barras")
        return codigo

    def _validar_sku_unico(self, sku: str, id_producto_actual: Optional[int] = None) -> None:
        existente = self.repository.find_by_sku(sku)
        if existente and existente.id_producto != id_producto_actual:
            raise BusinessException(f"Ya existe un producto registrado con el SKU: {sku}", "sku")

    def crear(self, request: ProductoRequest, id_usuario_actor: Optional[int]) -> Producto:
        self._validar_categoria_activa(request.id_categoria)
        self._validar_sku_unico(request.sku)
        codigo = self._resolver_codigo_barras(request.codigo_barras, request.generar_codigo_interno)
        producto = Producto(
            id_categoria=request.id_categoria, sku=request.sku, codigo_barras=codigo, nombre=request.nombre,
            precio_costo=request.precio_costo, pvp=request.pvp, iva_tarifa=request.iva_tarifa,
            stock_actual=request.stock_actual, stock_minimo=request.stock_minimo, ubicacion=request.ubicacion, activo=request.activo,
        )
        guardado = self.repository.save(producto)
        self.auditoria.registrar_evento(id_usuario_actor, "CATALOGO", "CREAR_PRODUCTO", f"Se registró el producto '{guardado.nombre}' (SKU {guardado.sku}, ID {guardado.id_producto})")
        return guardado

    def actualizar(self, id_producto: int, request: ProductoUpdateRequest, id_usuario_actor: Optional[int]) -> Producto:
        producto = self.obtener_por_id(id_producto)
        self._validar_categoria_activa(request.id_categoria)
        self._validar_sku_unico(request.sku, id_producto)
        codigo = self._resolver_codigo_barras(request.codigo_barras, request.generar_codigo_interno, id_producto)
        pvp_anterior = Decimal(str(producto.pvp))
        iva_anterior = Decimal(str(producto.iva_tarifa))
        cambio_precio = pvp_anterior != request.pvp or iva_anterior != request.iva_tarifa
        producto.id_categoria, producto.sku, producto.codigo_barras, producto.nombre = request.id_categoria, request.sku, codigo, request.nombre
        producto.precio_costo, producto.pvp, producto.iva_tarifa = request.precio_costo, request.pvp, request.iva_tarifa
        producto.stock_actual, producto.stock_minimo, producto.ubicacion, producto.activo = request.stock_actual, request.stock_minimo, request.ubicacion, request.activo
        detalle = f"Se modificó el producto '{producto.nombre}' (SKU {producto.sku}, ID {producto.id_producto})"
        if cambio_precio:
            historial = HistorialPrecioProducto(
                id_producto=producto.id_producto, id_usuario=id_usuario_actor,
                pvp_anterior=pvp_anterior, pvp_nuevo=request.pvp,
                iva_tarifa_anterior=iva_anterior, iva_tarifa_nueva=request.iva_tarifa,
                fecha_hora=datetime.now(), disponible_reimpresion=True,
            )
            auditoria = AuditoriaLog(
                id_usuario=id_usuario_actor, modulo="CATALOGO", accion="CAMBIO_PRECIO_PRODUCTO",
                detalle=f"{detalle}; PVP {pvp_anterior} -> {request.pvp}; IVA {iva_anterior}% -> {request.iva_tarifa}%",
                fecha_hora=datetime.now(),
            )
            actualizado = self.repository.save_con_cambio_precio(producto, historial, auditoria)
        else:
            actualizado = self.repository.save(producto)
            self.auditoria.registrar_evento(id_usuario_actor, "CATALOGO", "MODIFICAR_PRODUCTO", detalle)
        return actualizado

    def cambiar_estado(self, id_producto: int, activo: bool, id_usuario_actor: Optional[int]) -> Producto:
        producto = self.obtener_por_id(id_producto)
        producto.activo = activo
        actualizado = self.repository.save(producto)
        accion, estado = ("ACTIVAR_PRODUCTO", "Activo") if activo else ("INACTIVAR_PRODUCTO", "Inactivo")
        self.auditoria.registrar_evento(id_usuario_actor, "CATALOGO", accion, f"Se cambió el estado del producto '{actualizado.nombre}' (ID {actualizado.id_producto}) a {estado}")
        return actualizado

    def inactivar(self, id_producto: int, id_usuario_actor: Optional[int]) -> Producto:
        return self.cambiar_estado(id_producto, False, id_usuario_actor)
