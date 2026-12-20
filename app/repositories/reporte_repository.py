from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import func, inspect, select, text
from sqlalchemy.orm import Session

from app.models.caja_turno import CajaTurno
from app.models.cliente import CONSUMIDOR_FINAL_IDENTIFICACION, Cliente
from app.models.pago import Pago
from app.models.venta import Venta
from app.repositories.caja_repository import ESTADO_TURNO_CERRADA


class ReporteRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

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

    def obtener_inventario(self, solo_bajo_stock: bool = False, umbral: int = 5) -> tuple[bool, list[dict]]:
        inspector = inspect(self.db.get_bind())
        if "productos" not in set(inspector.get_table_names()):
            return False, []

        columnas = {c["name"] for c in inspector.get_columns("productos")}
        col_sku = "sku" if "sku" in columnas else "NULL AS sku"
        col_pvp = "pvp" if "pvp" in columnas else "0 AS pvp"
        col_activo = "activo" if "activo" in columnas else "1 AS activo"

        query = f"""
            SELECT id_producto, {col_sku}, nombre, stock_actual, {col_pvp}, {col_activo}
            FROM productos
        """
        params: dict = {}
        if solo_bajo_stock:
            if "stock_minimo" in columnas:
                query += " WHERE stock_actual <= stock_minimo"
            else:
                query += " WHERE stock_actual <= :umbral"
                params["umbral"] = umbral
        query += " ORDER BY stock_actual ASC, id_producto ASC"

        rows = self.db.execute(text(query), params).all()
        items = [
            {
                "id_producto": int(r[0]),
                "sku": str(r[1]) if r[1] is not None else None,
                "nombre": str(r[2]),
                "stock_actual": int(r[3] or 0),
                "pvp": Decimal(str(r[4] or "0.00")),
                "activo": bool(r[5]),
            }
            for r in rows
        ]
        return True, items