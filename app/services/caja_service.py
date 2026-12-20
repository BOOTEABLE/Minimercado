from decimal import Decimal
from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.caja_turno import CajaTurno
from app.repositories.caja_repository import ESTADO_TURNO_ABIERTA, CajaRepository
from app.schemas.caja_schema import CajaAbrirRequest
from app.services.auditoria_service import AuditoriaService


class CajaService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CajaRepository(db)
        self.auditoria = AuditoriaService(db)

    def abrir_turno(self, payload: CajaAbrirRequest, id_usuario: int) -> CajaTurno:
        existente = self.repo.get_turno_abierto_by_usuario(id_usuario)
        if existente:
            raise BusinessException(
                f"Ya existe un turno abierto (id_turno={existente.id_turno}) para el usuario",
                "id_turno",
            )

        turno = CajaTurno(
            id_usuario=id_usuario,
            terminal_pos=payload.terminal_pos.strip(),
            base_inicial=payload.base_inicial,
            saldo_esperado=payload.base_inicial,
            estado=ESTADO_TURNO_ABIERTA,
        )
        guardado = self.repo.save(turno)
        self.auditoria.registrar_evento(
            id_usuario,
            "CAJA",
            "APERTURA_TURNO",
            f"id_turno={guardado.id_turno}, terminal={guardado.terminal_pos}",
        )
        return guardado

    def obtener_turno_vigente(self, id_usuario: int) -> CajaTurno:
        turno = self.repo.get_turno_abierto_by_usuario(id_usuario)
        if not turno:
            raise BusinessException("No hay un turno de caja abierto para el usuario", "estado")
        return turno

    def obtener_por_id(self, id_turno: int) -> CajaTurno:
        turno = self.repo.get_by_id(id_turno)
        if not turno:
            raise ResourceNotFoundException(f"Turno {id_turno} no encontrado", "id_turno")
        return turno