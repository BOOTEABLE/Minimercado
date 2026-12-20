from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException
from app.models.pago import Pago
from app.repositories.pago_repository import PagoRepository
from app.schemas.pago_schema import PagoItemRequest, PagoItemResponse, RegistrarPagosRequest, ResumenCobroResponse
from app.services.adapters import CajaPortAdapter
from app.services.auditoria_service import AuditoriaService
from app.services.venta_service import VentaService

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def _dinero(valor: Decimal) -> Decimal:
    return Decimal(str(valor)).quantize(CENT, rounding=ROUND_HALF_UP)


class PagoService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = PagoRepository(db)
        self.caja_adapter = CajaPortAdapter(db)

    def procesar_pagos_en_sesion(self, id_venta: int, items: list[PagoItemRequest]) -> ResumenCobroResponse:
        """
        Registra pagos y actualiza saldo_esperado usando únicamente flush() en la sesión compartida.
        Ideal para invocarse dentro de una transacción ACID mayor sin commits intermedios.
        """
        venta = VentaService(self.db).obtener_por_id(id_venta)
        if getattr(venta, "estado", "COMPLETADA") == "ANULADA":
            raise BusinessException("No se puede registrar pagos sobre una venta anulada", "id_venta")

        existentes = self.repo.list_by_venta(id_venta)
        if existentes:
            raise BusinessException(f"La venta {id_venta} ya tiene pagos registrados", "id_venta")

        total_venta = _dinero(Decimal(str(venta.total)))
        total_efectivo = ZERO
        total_no_efectivo = ZERO

        for item in items:
            monto = _dinero(item.monto)
            if item.medio_pago == "EFECTIVO":
                total_efectivo += monto
            else:
                total_no_efectivo += monto

        if total_no_efectivo > total_venta:
            raise BusinessException(
                "Los pagos con tarjeta o transferencia no pueden superar el total de la venta",
                "monto",
            )

        total_recibido = _dinero(total_efectivo + total_no_efectivo)
        if total_recibido < total_venta:
            faltante = _dinero(total_venta - total_recibido)
            raise BusinessException(f"Monto insuficiente para cubrir la venta (faltan {faltante})", "monto")

        vuelto = _dinero(total_recibido - total_venta)
        if vuelto > ZERO and total_efectivo < vuelto:
            raise BusinessException("El vuelto solo puede originarse por excedente en efectivo", "monto")

        efectivo_neto_caja = _dinero(total_efectivo - vuelto)

        entidades = [
            Pago(
                id_venta=id_venta,
                medio_pago=item.medio_pago,
                monto=_dinero(item.monto),
                referencia=item.referencia,
            )
            for item in items
        ]
        self.repo.add_all_flush(entidades)

        if efectivo_neto_caja > ZERO:
            self.caja_adapter.acumular_efectivo_turno(venta.id_turno, efectivo_neto_caja)

        return ResumenCobroResponse(
            id_venta=id_venta,
            total_venta=total_venta,
            total_recibido=total_recibido,
            efectivo_neto_caja=efectivo_neto_caja,
            vuelto=vuelto,
            pagos=[PagoItemResponse.model_validate(p) for p in entidades],
        )

    def registrar_pagos(self, payload: RegistrarPagosRequest, id_usuario: int | None) -> ResumenCobroResponse:
        """Punto de entrada REST: ejecuta la operación en transacción y confirma al final."""
        try:
            resumen = self.procesar_pagos_en_sesion(payload.id_venta, payload.pagos)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        AuditoriaService(self.db).registrar_evento(
            id_usuario,
            "PAGOS",
            "REGISTRAR_PAGO",
            f"id_venta={resumen.id_venta}, total={resumen.total_venta}, vuelto={resumen.vuelto}",
        )
        return resumen

    def obtener_pagos_venta(self, id_venta: int) -> list[PagoItemResponse]:
        VentaService(self.db).obtener_por_id(id_venta)
        return [PagoItemResponse.model_validate(p) for p in self.repo.list_by_venta(id_venta)]