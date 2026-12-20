from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ForbiddenException, ResourceNotFoundException
from app.models.caja_turno import CajaTurno
from app.models.configuracion_general import ConfiguracionGeneral
from app.repositories.caja_repository import (
    ESTADO_TURNO_ABIERTA,
    ESTADO_TURNO_CERRADA,
    CajaRepository,
)
from app.schemas.caja_schema import CajaAbrirRequest, CajaArqueoCerrarRequest
from app.services.auditoria_service import AuditoriaService

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def _dinero(valor: Decimal) -> Decimal:
    return Decimal(str(valor)).quantize(CENT, rounding=ROUND_HALF_UP)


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

        base = _dinero(payload.base_inicial)
        turno = CajaTurno(
            id_usuario=id_usuario,
            terminal_pos=payload.terminal_pos.strip(),
            base_inicial=base,
            saldo_esperado=base,
            estado=ESTADO_TURNO_ABIERTA,
        )
        guardado = self.repo.save(turno)
        self.auditoria.registrar_evento(
            id_usuario,
            "CAJA",
            "APERTURA_TURNO",
            f"id_turno={guardado.id_turno}, terminal={guardado.terminal_pos}, base={guardado.base_inicial}",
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

    def _generar_num_cierre(self, id_turno: int) -> str:
        config = self.db.scalar(
            select(ConfiguracionGeneral).order_by(ConfiguracionGeneral.id_config).with_for_update().limit(1)
        )
        if config is not None and hasattr(config, "secuencial_cierre_caja"):
            actual = getattr(config, "secuencial_cierre_caja") or 1
            setattr(config, "secuencial_cierre_caja", int(actual) + 1)
            return f"CIE-{int(actual):09d}"
        return f"CIE-{id_turno:09d}"

    def _ejecutar_cierre(
        self,
        turno: CajaTurno,
        payload: CajaArqueoCerrarRequest,
        id_usuario_actor: int,
        es_admin: bool = False,
    ) -> CajaTurno:
        if turno.estado == ESTADO_TURNO_CERRADA:
            raise BusinessException(
                f"El turno {turno.id_turno} ya fue cerrado de forma definitiva e irreversible",
                "estado",
            )

        if turno.id_usuario != id_usuario_actor and not es_admin:
            raise ForbiddenException("Solo el cajero titular o un Administrador puede cerrar este turno", "id_usuario")

        try:
            esperado = _dinero(Decimal(str(turno.saldo_esperado)))
            declarado = _dinero(Decimal(str(payload.saldo_declarado)))
            diferencia = _dinero(declarado - esperado)

            if diferencia == ZERO:
                tipo_resultado = "CUADRADO"
            elif diferencia > ZERO:
                tipo_resultado = "SOBRANTE"
            else:
                tipo_resultado = "FALTANTE"

            turno.saldo_declarado = declarado
            turno.diferencia = diferencia
            turno.tipo_resultado = tipo_resultado
            turno.num_cierre = self._generar_num_cierre(turno.id_turno)
            turno.observacion_cierre = payload.observacion
            turno.estado = ESTADO_TURNO_CERRADA
            turno.fecha_cierre = datetime.now()

            self.db.add(turno)
            self.db.commit()
            self.db.refresh(turno)
        except Exception:
            self.db.rollback()
            raise

        self.auditoria.registrar_evento(
            id_usuario_actor,
            "CAJA",
            "CIERRE_TURNO",
            (
                f"id_turno={turno.id_turno}, num_cierre={turno.num_cierre}, "
                f"esperado={turno.saldo_esperado}, declarado={turno.saldo_declarado}, "
                f"diferencia={turno.diferencia}, resultado={turno.tipo_resultado}"
            ),
        )
        return turno

    def cerrar_turno_vigente(
        self,
        payload: CajaArqueoCerrarRequest,
        id_usuario: int,
    ) -> CajaTurno:
        turno = self.obtener_turno_vigente(id_usuario)
        return self._ejecutar_cierre(turno, payload, id_usuario_actor=id_usuario, es_admin=False)

    def cerrar_turno_por_id(
        self,
        id_turno: int,
        payload: CajaArqueoCerrarRequest,
        id_usuario_actor: int,
        es_admin: bool = False,
    ) -> CajaTurno:
        turno = self.obtener_por_id(id_turno)
        return self._ejecutar_cierre(turno, payload, id_usuario_actor=id_usuario_actor, es_admin=es_admin)

    def listar_cierres(self) -> list[CajaTurno]:
        return self.repo.list_cerrados()