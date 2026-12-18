from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.auditoria_log import AuditoriaLog
from app.repositories.auditoria_repository import AuditoriaRepository


class AuditoriaService:
    """Servicio inmutable de Bitácora de Auditoría (RF-01.04, DA-03)."""

    def __init__(self, db: Session) -> None:
        self.repository = AuditoriaRepository(db)

    def registrar_evento(
        self,
        id_usuario: Optional[int],
        modulo: str,
        accion: str,
        detalle: Optional[str] = None,
    ) -> AuditoriaLog:
        log = AuditoriaLog(
            id_usuario=id_usuario,
            modulo=(modulo or "GENERAL").strip().upper(),
            accion=(accion or "EVENTO").strip().upper(),
            detalle=detalle,
            fecha_hora=datetime.now(),
        )
        return self.repository.save(log)

    def consultar(
        self,
        id_usuario: Optional[int] = None,
        modulo: Optional[str] = None,
        desde: Optional[datetime] = None,
        hasta: Optional[datetime] = None,
    ) -> List[AuditoriaLog]:
        return self.repository.find_by_filters(id_usuario, modulo, desde, hasta)
