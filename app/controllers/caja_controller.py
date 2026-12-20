from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.caja_schema import CajaAbrirRequest, CajaTurnoResponse
from app.services.caja_service import CajaService

router = APIRouter(prefix="/api/caja", tags=["Caja"])


@router.post("/turnos/abrir", response_model=ResponseRest[CajaTurnoResponse], status_code=201)
def abrir_turno(
    payload: CajaAbrirRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    turno = CajaService(db).abrir_turno(payload, current_user.id_usuario)
    return ResponseRest.ok(CajaTurnoResponse.model_validate(turno))


@router.get("/turnos/vigente", response_model=ResponseRest[CajaTurnoResponse])
def turno_vigente(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    turno = CajaService(db).obtener_turno_vigente(current_user.id_usuario)
    return ResponseRest.ok(CajaTurnoResponse.model_validate(turno))