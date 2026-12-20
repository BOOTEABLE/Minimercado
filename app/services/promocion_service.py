from datetime import date
from sqlalchemy.orm import Session

from app.models.promocion import Promocion
from app.repositories.promocion_repository import PromocionRepository
from app.schemas.promocion_schema import PromocionRequest
from app.services.auditoria_service import AuditoriaService


class PromocionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = PromocionRepository(db)

    def listar_vigentes(self, hoy: date | None = None) -> list[Promocion]:
        return self.repository.vigentes(hoy or date.today())

    def crear(self, request: PromocionRequest, id_usuario: int) -> Promocion:
        promocion = Promocion(**request.model_dump())
        try:
            self.repository.agregar(promocion)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        AuditoriaService(self.db).registrar_evento(
            id_usuario,
            "VENTAS",
            "CREAR_PROMOCION",
            f"Promoción {promocion.id_promocion}: {promocion.nombre}",
        )
        return promocion
