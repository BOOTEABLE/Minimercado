from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.repositories.etiqueta_repository import EtiquetaRepository
from app.schemas.etiqueta_schema import CambioPrecioEtiquetaResponse, EtiquetaPrecioResponse, EtiquetasProductosRequest, precio_con_iva


class EtiquetaService:
    """Prepara datos estructurados para impresión y reimpresión de etiquetas (RF-03.10, RF-03.12)."""

    def __init__(self, db: Session) -> None:
        self.repository = EtiquetaRepository(db)

    @staticmethod
    def _etiqueta(producto, categoria, cantidad: int, **extra) -> EtiquetaPrecioResponse:
        if not producto.codigo_barras:
            raise BusinessException("El producto no dispone de un código EAN-13 para imprimir etiqueta", "codigo_barras")
        return EtiquetaPrecioResponse(
            id_producto=producto.id_producto, nombre=producto.nombre, sku=producto.sku,
            codigo_ean13=producto.codigo_barras, unidad_medida=categoria.unidad_medida,
            precio_sin_iva=producto.pvp, iva_tarifa=producto.iva_tarifa,
            precio_con_iva=precio_con_iva(producto.pvp, producto.iva_tarifa), cantidad_etiquetas=cantidad,
            **extra,
        )

    def etiquetas_productos(self, request: EtiquetasProductosRequest) -> list[EtiquetaPrecioResponse]:
        solicitados = {item.id_producto: item.cantidad_etiquetas for item in request.productos}
        encontrados = self.repository.find_productos_con_categoria(list(solicitados))
        encontrados_por_id = {producto.id_producto: (producto, categoria) for producto, categoria in encontrados}
        faltantes = [str(identificador) for identificador in solicitados if identificador not in encontrados_por_id]
        if faltantes:
            raise ResourceNotFoundException(f"No existen productos con ID: {', '.join(faltantes)}", "id_producto")
        etiquetas = []
        for item in request.productos:
            producto, categoria = encontrados_por_id[item.id_producto]
            if not producto.activo:
                raise BusinessException(f"No se pueden imprimir etiquetas de un producto inactivo: {producto.nombre}", "id_producto")
            etiquetas.append(self._etiqueta(producto, categoria, item.cantidad_etiquetas))
        return etiquetas

    def etiquetas_recepcion(self, id_recepcion: int) -> list[EtiquetaPrecioResponse]:
        detalles = self.repository.find_detalles_recepcion(id_recepcion)
        if not detalles:
            if not self.repository.existe_recepcion(id_recepcion):
                raise ResourceNotFoundException(f"No existe una recepción con ID {id_recepcion}", "id_recepcion")
            return []
        etiquetas = []
        for detalle, producto, categoria, recepcion in detalles:
            if detalle.cantidad_ingresada_stock <= 0 or not producto.activo:
                continue
            etiquetas.append(self._etiqueta(
                producto, categoria, detalle.cantidad_ingresada_stock, lote=detalle.lote,
                fecha_caducidad=detalle.fecha_caducidad, id_recepcion=recepcion.id_recepcion,
                fecha_recepcion=recepcion.fecha_recepcion,
            ))
        return etiquetas

    def cambios_precios(self, limite: int = 50, solo_disponibles: bool = True, id_producto: int | None = None) -> list[CambioPrecioEtiquetaResponse]:
        if limite < 1 or limite > 200:
            raise BusinessException("El límite debe estar entre 1 y 200", "limite")
        return [CambioPrecioEtiquetaResponse(
            id_historial_precio=historial.id_historial_precio, id_producto=producto.id_producto,
            nombre=producto.nombre, sku=producto.sku, codigo_ean13=producto.codigo_barras,
            unidad_medida=categoria.unidad_medida, pvp_anterior=historial.pvp_anterior,
            pvp_nuevo=historial.pvp_nuevo, iva_tarifa_anterior=historial.iva_tarifa_anterior,
            iva_tarifa_nueva=historial.iva_tarifa_nueva,
            precio_anterior_con_iva=precio_con_iva(historial.pvp_anterior, historial.iva_tarifa_anterior),
            precio_nuevo_con_iva=precio_con_iva(historial.pvp_nuevo, historial.iva_tarifa_nueva),
            fecha_hora=historial.fecha_hora, id_usuario=historial.id_usuario,
            disponible_reimpresion=historial.disponible_reimpresion,
        ) for historial, producto, categoria in self.repository.find_historial_precios(limite, solo_disponibles, id_producto)]
