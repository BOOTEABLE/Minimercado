from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.config.database import get_db
from app.config.security import CurrentUser, require_admin, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.promocion_schema import PromocionRequest, PromocionResponse
from app.services.promocion_service import PromocionService

router = APIRouter(prefix="/api/promociones", tags=["Promociones"])


@router.get("/vigentes", response_model=ResponseRest[PromocionResponse])
def listar_vigentes(db: Session = Depends(get_db), _: CurrentUser = Depends(get_current_user)):
    return ResponseRest.ok_list([PromocionResponse.model_validate(p) for p in PromocionService(db).listar_vigentes()])


@router.post("", response_model=ResponseRest[PromocionResponse])
def crear(request: PromocionRequest, db: Session = Depends(get_db), current_user: CurrentUser = Depends(require_admin)):
    promo = PromocionService(db).crear(request, current_user.id_usuario)
    return ResponseRest.ok(PromocionResponse.model_validate(promo))
