from typing import Optional
from sqlalchemy.orm import Session

from app.models.caja_turno import CajaTurno

ESTADO_TURNO_ABIERTA = "ABIERTA"


class CajaRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_turno_abierto_by_usuario(self, id_usuario: int) -> Optional[CajaTurno]:
        return (
            self.db.query(CajaTurno)
            .filter(
                CajaTurno.id_usuario == id_usuario,
                CajaTurno.estado == ESTADO_TURNO_ABIERTA,
            )
            .order_by(CajaTurno.id_turno.desc())
            .first()
        )

    def get_by_id(self, id_turno: int) -> Optional[CajaTurno]:
        return self.db.query(CajaTurno).filter(CajaTurno.id_turno == id_turno).first()

    def save(self, turno: CajaTurno) -> CajaTurno:
        self.db.add(turno)
        self.db.commit()
        self.db.refresh(turno)
        return turno