from decimal import Decimal
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.caja_turno import CajaTurno
from app.models.cliente import CONSUMIDOR_FINAL_IDENTIFICACION, Cliente
from app.repositories.caja_repository import ESTADO_TURNO_ABIERTA, CajaRepository
from app.repositories.cliente_repository import ClienteRepository
from app.services.cliente_service import ClienteService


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
