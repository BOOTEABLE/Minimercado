from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.config.database import get_db
from app.config.security import CurrentUser, require_admin, get_current_user
from app.models.promocion import Promocion
from app.repositories.promocion_repository import PromocionRepository
from app.response.response_rest import ResponseRest
from app.schemas.promocion_schema import PromocionRequest, PromocionResponse

router = APIRouter(prefix="/api/promociones", tags=["Promociones"])


@router.get("/vigentes", response_model=ResponseRest[PromocionResponse])
def listar_vigentes(db: Session = Depends(get_db), _: CurrentUser = Depends(get_current_user)):
    return ResponseRest.ok_list([PromocionResponse.model_validate(p) for p in PromocionRepository(db).vigentes(date.today())])


@router.post("", response_model=ResponseRest[PromocionResponse])
def crear(request: PromocionRequest, db: Session = Depends(get_db), _: CurrentUser = Depends(require_admin)):
    promo = Promocion(**request.model_dump())
    db.add(promo)
    db.commit()
    db.refresh(promo)
    return ResponseRest.ok(PromocionResponse.model_validate(promo))
