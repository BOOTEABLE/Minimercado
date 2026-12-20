from decimal import Decimal
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.caja_turno import CajaTurno
from app.models.cliente import CONSUMIDOR_FINAL_IDENTIFICACION, Cliente
from app.models.auditoria_log import AuditoriaLog
from app.models.movimiento_kardex import MovimientoKardex
from app.models.producto import Producto
from app.repositories.caja_repository import ESTADO_TURNO_ABIERTA, CajaRepository
from app.repositories.cliente_repository import ClienteRepository
from app.services.cliente_service import ClienteService


class InventarioPortAdapter:
    """Adaptador de Persona 2 para ventas POS; participa en la transacción de Venta sin commit propio."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def buscar_producto(self, *, codigo: str | None = None, sku: str | None = None, nombre: str | None = None) -> list[Producto]:
        query = self.db.query(Producto).filter(Producto.activo.is_(True))
        if codigo:
            query = query.filter(Producto.codigo_barras == codigo.strip())
        if sku:
            query = query.filter(Producto.sku == sku.strip().upper())
        if nombre:
            query = query.filter(Producto.nombre.ilike(f"%{nombre.strip()}%"))
        return query.order_by(Producto.nombre.asc(), Producto.id_producto.asc()).all()

    def obtener_producto(self, id_producto: int) -> Producto | None:
        return self.db.query(Producto).filter(Producto.id_producto == id_producto).first()

    def descontar_stock(self, session: Session, id_producto: int, cantidad: int, id_usuario: int, motivo: str) -> None:
        if cantidad <= 0:
            raise BusinessException("La cantidad a descontar debe ser mayor que cero", "cantidad")
        producto = (
            session.query(Producto)
            .filter(Producto.id_producto == id_producto)
            .with_for_update()
            .first()
        )
        if not producto:
            raise ResourceNotFoundException(f"No existe un producto con ID {id_producto}", "id_producto")
        if not producto.activo:
            raise BusinessException("No se puede descontar stock de un producto inactivo", "id_producto")
        saldo_anterior = int(producto.stock_actual)
        saldo_resultante = saldo_anterior - cantidad
        if saldo_resultante < 0:
            raise BusinessException("Stock insuficiente para completar la venta", "stock")

        producto.stock_actual = saldo_resultante
        session.add(MovimientoKardex(
            id_producto=producto.id_producto, id_usuario=id_usuario, tipo="SALIDA_VENTA", cantidad=cantidad,
            saldo_anterior=saldo_anterior, saldo_resultante=saldo_resultante, motivo=motivo[:200],
        ))
        session.add(AuditoriaLog(
            id_usuario=id_usuario, modulo="INVENTARIO", accion="SALIDA_VENTA_STOCK",
            detalle=f"Producto {producto.id_producto}: {saldo_anterior} -> {saldo_resultante}; venta: {motivo}",
        ))
        session.flush()


class CajaPortAdapter:
    """Adaptador real de Persona 5 para CajaPort (Persona 4)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CajaRepository(db)

    def obtener_turno_abierto(self, id_usuario: int) -> CajaTurno | None:
        return self.repo.get_turno_abierto_by_usuario(id_usuario)

    def acumular_efectivo_turno(self, id_turno: int, monto_efectivo: Decimal) -> None:
        """Suma efectivo neto al saldo_esperado usando flush() sin hacer commit propio."""
        turno = self.repo.get_by_id(id_turno)
        if not turno or turno.estado != ESTADO_TURNO_ABIERTA:
            raise BusinessException("No existe un turno ABIERTA válido para acreditar el cobro", "id_turno")
        turno.saldo_esperado = Decimal(str(turno.saldo_esperado)) + Decimal(str(monto_efectivo))
        self.db.flush()


class ClientePortAdapter:
    """Adaptador real de Persona 5 para ClientePort (Persona 4)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ClienteRepository(db)
        self.service = ClienteService(db)

    def obtener_o_consumidor_final(self, identificacion: str | None) -> Cliente:
        if not identificacion or not identificacion.strip() or identificacion.strip() == CONSUMIDOR_FINAL_IDENTIFICACION:
            return self.service.obtener_o_crear_consumidor_final()

        limpia = identificacion.strip()
        cliente = self.repo.get_by_identificacion(limpia)
        if not cliente:
            raise ResourceNotFoundException(
                f"No existe un cliente registrado con identificación {limpia}",
                "identificacion_cliente",
            )
        return cliente

    def obtener_por_id(self, id_cliente: int) -> Cliente:
        return self.service.obtener(id_cliente)


class PagoPortAdapter:
    """Adaptador real de Persona 5 para PagoPort (Persona 4)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def obtener_pagos_de_venta(self, id_venta: int) -> list[dict]:
        inspector = inspect(self.db.get_bind())
        if "pagos" not in set(inspector.get_table_names()):
            return []

        rows = self.db.execute(
            text(
                """
                SELECT id_pago, id_venta, medio_pago, monto, referencia
                FROM pagos
                WHERE id_venta = :id_venta
                ORDER BY id_pago ASC
                """
            ),
            {"id_venta": id_venta},
        ).mappings().all()

        return [
            {
                "id_pago": r["id_pago"],
                "id_venta": r["id_venta"],
                "medio_pago": r["medio_pago"],
                "monto": Decimal(str(r["monto"])),
                "referencia": r["referencia"],
            }
            for r in rows
        ]

    def registrar_pagos_en_sesion(self, id_venta: int, pagos: list[dict]):
        from app.schemas.pago_schema import PagoItemRequest
        from app.services.pago_service import PagoService

        items = [PagoItemRequest(**p) if isinstance(p, dict) else p for p in pagos]
        return PagoService(self.db).procesar_pagos_en_sesion(id_venta, items)
