from datetime import datetime
from typing import List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.auditoria_log import AuditoriaLog


class AuditoriaRepository:
    """Capa de acceso a datos inmutable para 'auditoria_logs' (solo inserción y consulta)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save(self, log: AuditoriaLog) -> AuditoriaLog:
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def find_by_filters(
        self,
        id_usuario: Optional[int] = None,
        modulo: Optional[str] = None,
        desde: Optional[datetime] = None,
        hasta: Optional[datetime] = None,
    ) -> List[AuditoriaLog]:
        query = self.db.query(AuditoriaLog)
        if id_usuario is not None:
            query = query.filter(AuditoriaLog.id_usuario == id_usuario)
        if modulo:
            query = query.filter(func.lower(AuditoriaLog.modulo) == modulo.strip().lower())
        if desde is not None:
            query = query.filter(AuditoriaLog.fecha_hora >= desde)
        if hasta is not None:
            query = query.filter(AuditoriaLog.fecha_hora <= hasta)
        return query.order_by(AuditoriaLog.fecha_hora.desc(), AuditoriaLog.id_log.desc()).all()
