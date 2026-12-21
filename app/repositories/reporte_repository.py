from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.models.caja_turno import CajaTurno
from app.models.categoria import Categoria
from app.models.cliente import CONSUMIDOR_FINAL_IDENTIFICACION, Cliente
from app.models.detalle_venta import DetalleVenta
from app.models.pago import Pago
from app.models.producto import Producto
from app.models.venta import Venta
from app.repositories.caja_repository import ESTADO_TURNO_CERRADA


class ReporteRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _expresion_importe_linea():
        bruto = DetalleVenta.cantidad * DetalleVenta.precio_unit
        if hasattr(DetalleVenta, "base_imponible") and hasattr(DetalleVenta, "iva") and hasattr(DetalleVenta, "descuento"):
            base_col = getattr(DetalleVenta, "base_imponible")
            iva_col = getattr(DetalleVenta, "iva")
            desc_col = getattr(DetalleVenta, "descuento")
            return case(
                (base_col > 0, base_col + iva_col),
                (desc_col > 0, bruto - desc_col + iva_col),
                else_=bruto,
            )
        return bruto

    def listar_ventas(self, fecha_desde: date | None, fecha_hasta: date | None) -> list[Venta]:
        stmt = select(Venta).order_by(Venta.id_venta.desc())
        if hasattr(Venta, "estado"):
            stmt = stmt.where(getattr(Venta, "estado") != "ANULADA")
        if fecha_desde:
            stmt = stmt.where(Venta.fecha_hora >= datetime.combine(fecha_desde, time.min))
        if fecha_hasta:
            stmt = stmt.where(Venta.fecha_hora <= datetime.combine(fecha_hasta, time.max))
        return list(self.db.scalars(stmt).all())

    def resumen_medios_pago(self, ids_venta: list[int]) -> list[tuple[str, Decimal, int]]:
        if not ids_venta:
            return []
        stmt = (
            select(
                Pago.medio_pago,
                func.coalesce(func.sum(Pago.monto), 0),
                func.count(Pago.id_pago),
            )
            .where(Pago.id_venta.in_(ids_venta))
            .group_by(Pago.medio_pago)
            .order_by(Pago.medio_pago.asc())
        )
        rows = self.db.execute(stmt).all()
        return [(str(r[0]), Decimal(str(r[1])), int(r[2])) for r in rows]

    def ventas_por_producto(
        self,
        fecha_desde: date | None,
        fecha_hasta: date | None,
        id_categoria: int | None = None,
    ) -> list[dict]:
        importe_expr = func.coalesce(func.sum(self._expresion_importe_linea()), 0)
        unidades_expr = func.coalesce(func.sum(DetalleVenta.cantidad), 0)

        stmt = (
            select(
                Producto.id_producto,
                Producto.sku,
                Producto.nombre,
                Categoria.id_categoria,
                Categoria.nombre,
                unidades_expr.label("unidades"),
                importe_expr.label("importe"),
            )
            .join(Venta, Venta.id_venta == DetalleVenta.id_venta)
            .join(Producto, Producto.id_producto == DetalleVenta.id_producto)
            .join(Categoria, Categoria.id_categoria == Producto.id_categoria)
        )
        if hasattr(Venta, "estado"):
            stmt = stmt.where(getattr(Venta, "estado") != "ANULADA")
        if fecha_desde:
            stmt = stmt.where(Venta.fecha_hora >= datetime.combine(fecha_desde, time.min))
        if fecha_hasta:
            stmt = stmt.where(Venta.fecha_hora <= datetime.combine(fecha_hasta, time.max))
        if id_categoria is not None:
            stmt = stmt.where(Categoria.id_categoria == id_categoria)

        stmt = stmt.group_by(
            Producto.id_producto,
            Producto.sku,
            Producto.nombre,
            Categoria.id_categoria,
            Categoria.nombre,
        ).order_by(importe_expr.desc(), unidades_expr.desc())

        rows = self.db.execute(stmt).all()
        return [
            {
                "id_producto": int(r[0]),
                "sku": str(r[1]),
                "producto": str(r[2]),
                "id_categoria": int(r[3]),
                "categoria": str(r[4]),
                "unidades_vendidas": int(r[5] or 0),
                "total_vendido": Decimal(str(r[6] or "0.00")),
            }
            for r in rows
        ]

    def ventas_por_categoria(
        self,
        fecha_desde: date | None,
        fecha_hasta: date | None,
    ) -> list[dict]:
        importe_expr = func.coalesce(func.sum(self._expresion_importe_linea()), 0)
        unidades_expr = func.coalesce(func.sum(DetalleVenta.cantidad), 0)

        stmt = (
            select(
                Categoria.id_categoria,
                Categoria.nombre,
                unidades_expr.label("unidades"),
                importe_expr.label("importe"),
            )
            .join(Venta, Venta.id_venta == DetalleVenta.id_venta)
            .join(Producto, Producto.id_producto == DetalleVenta.id_producto)
            .join(Categoria, Categoria.id_categoria == Producto.id_categoria)
        )
        if hasattr(Venta, "estado"):
            stmt = stmt.where(getattr(Venta, "estado") != "ANULADA")
        if fecha_desde:
            stmt = stmt.where(Venta.fecha_hora >= datetime.combine(fecha_desde, time.min))
        if fecha_hasta:
            stmt = stmt.where(Venta.fecha_hora <= datetime.combine(fecha_hasta, time.max))

        stmt = stmt.group_by(Categoria.id_categoria, Categoria.nombre).order_by(
            importe_expr.desc(), unidades_expr.desc()
        )

        rows = self.db.execute(stmt).all()
        return [
            {
                "id_categoria": int(r[0]),
                "categoria": str(r[1]),
                "unidades_vendidas": int(r[2] or 0),
                "total_vendido": Decimal(str(r[3] or "0.00")),
            }
            for r in rows
        ]

    def listar_cierres(self, fecha_desde: date | None, fecha_hasta: date | None) -> list[CajaTurno]:
        stmt = (
            select(CajaTurno)
            .where(CajaTurno.estado == ESTADO_TURNO_CERRADA)
            .order_by(CajaTurno.fecha_cierre.desc(), CajaTurno.id_turno.desc())
        )
        if fecha_desde:
            stmt = stmt.where(CajaTurno.fecha_cierre >= datetime.combine(fecha_desde, time.min))
        if fecha_hasta:
            stmt = stmt.where(CajaTurno.fecha_cierre <= datetime.combine(fecha_hasta, time.max))
        return list(self.db.scalars(stmt).all())

    def obtener_ranking_clientes(
        self,
        fecha_desde: date | None,
        fecha_hasta: date | None,
        limite: int = 10,
    ) -> list[tuple[int, str, str, int, Decimal]]:
        stmt = (
            select(
                Cliente.id_cliente,
                Cliente.identificacion,
                Cliente.nombres,
                func.count(Venta.id_venta).label("compras"),
                func.coalesce(func.sum(Venta.total), 0).label("monto_total"),
            )
            .join(Venta, Venta.id_cliente == Cliente.id_cliente)
            .where(
                Cliente.identificacion != CONSUMIDOR_FINAL_IDENTIFICACION,
                Cliente.consumidor_final.is_(False),
            )
        )
        if hasattr(Venta, "estado"):
            stmt = stmt.where(getattr(Venta, "estado") != "ANULADA")
        if fecha_desde:
            stmt = stmt.where(Venta.fecha_hora >= datetime.combine(fecha_desde, time.min))
        if fecha_hasta:
            stmt = stmt.where(Venta.fecha_hora <= datetime.combine(fecha_hasta, time.max))

        stmt = (
            stmt.group_by(Cliente.id_cliente, Cliente.identificacion, Cliente.nombres)
            .order_by(func.sum(Venta.total).desc(), func.count(Venta.id_venta).desc())
            .limit(limite)
        )
        rows = self.db.execute(stmt).all()
        return [
            (int(r[0]), str(r[1]), str(r[2]), int(r[3]), Decimal(str(r[4])))
            for r in rows
        ]

    def obtener_inventario(
        self,
        solo_bajo_stock: bool = False,
        umbral: int = 5,
        id_categoria: int | None = None,
        solo_activos: bool = False,
    ) -> tuple[bool, list[dict]]:
        stmt = (
            select(
                Producto.id_producto,
                Producto.sku,
                Producto.nombre,
                Producto.id_categoria,
                Categoria.nombre.label("categoria_nombre"),
                Producto.stock_actual,
                Producto.stock_minimo,
                Producto.precio_costo,
                Producto.pvp,
                Producto.activo,
            )
            .outerjoin(Categoria, Categoria.id_categoria == Producto.id_categoria)
        )

        if solo_activos:
            stmt = stmt.where(Producto.activo.is_(True))
        if id_categoria is not None:
            stmt = stmt.where(Producto.id_categoria == id_categoria)
        if solo_bajo_stock:
            stmt = stmt.where(
                or_(
                    Producto.stock_actual <= Producto.stock_minimo,
                    Producto.stock_actual <= umbral,
                )
            )

        stmt = stmt.order_by(Producto.stock_actual.asc(), Producto.id_producto.asc())
        rows = self.db.execute(stmt).all()

        items = [
            {
                "id_producto": int(r[0]),
                "sku": str(r[1]) if r[1] is not None else None,
                "nombre": str(r[2]),
                "id_categoria": int(r[3]) if r[3] is not None else None,
                "categoria": str(r[4]) if r[4] is not None else "Sin categoría",
                "stock_actual": int(r[5] or 0),
                "stock_minimo": int(r[6] or 0),
                "precio_costo": Decimal(str(r[7] or "0.00")),
                "pvp": Decimal(str(r[8] or "0.00")),
                "activo": bool(r[9]),
            }
            for r in rows
        ]
        return True, items