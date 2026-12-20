from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.caja_turno import CajaTurno

ESTADO_TURNO_ABIERTA = "ABIERTA"
ESTADO_TURNO_CERRADA = "CERRADA"


class CajaRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, id_turno: int) -> CajaTurno | None:
        return self.db.get(CajaTurno, id_turno)

    def get_turno_abierto_by_usuario(self, id_usuario: int) -> CajaTurno | None:
        stmt = (
            select(CajaTurno)
            .where(CajaTurno.id_usuario == id_usuario, CajaTurno.estado == ESTADO_TURNO_ABIERTA)
            .order_by(CajaTurno.id_turno.desc())
            .limit(1)
        )
        return self.db.scalar(stmt)

    def list_cerrados(self) -> list[CajaTurno]:
        stmt = (
            select(CajaTurno)
            .where(CajaTurno.estado == ESTADO_TURNO_CERRADA)
            .order_by(CajaTurno.fecha_cierre.desc(), CajaTurno.id_turno.desc())
        )
        return list(self.db.scalars(stmt).all())

    def save(self, turno: CajaTurno) -> CajaTurno:
        self.db.add(turno)
        self.db.commit()
        self.db.refresh(turno)
        return turno