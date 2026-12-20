from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.caja_schema import (
    CajaAbrirRequest,
    CajaArqueoCerrarRequest,
    CajaTurnoCiegoResponse,
    CajaTurnoResponse,
)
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


@router.get("/turnos/vigente/ciego", response_model=ResponseRest[CajaTurnoCiegoResponse])
def turno_vigente_arqueo_ciego(
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    turno = CajaService(db).obtener_turno_vigente(current_user.id_usuario)
    return ResponseRest.ok(CajaTurnoCiegoResponse.model_validate(turno))


@router.post("/turnos/cerrar", response_model=ResponseRest[CajaTurnoResponse])
def cerrar_turno_vigente(
    payload: CajaArqueoCerrarRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    turno = CajaService(db).cerrar_turno_vigente(payload, current_user.id_usuario)
    return ResponseRest.ok(CajaTurnoResponse.model_validate(turno))


@router.post("/turnos/{id_turno}/cerrar", response_model=ResponseRest[CajaTurnoResponse])
def cerrar_turno_por_id(
    id_turno: int,
    payload: CajaArqueoCerrarRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    rol_nombre = (getattr(current_user, "rol", "") or "").strip().lower()
    es_admin = rol_nombre == "administrador"
    turno = CajaService(db).cerrar_turno_por_id(
        id_turno=id_turno,
        payload=payload,
        id_usuario_actor=current_user.id_usuario,
        es_admin=es_admin,
    )
    return ResponseRest.ok(CajaTurnoResponse.model_validate(turno))


@router.get("/turnos/cierres", response_model=ResponseRest[CajaTurnoResponse])
def listar_cierres(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    cierres = [CajaTurnoResponse.model_validate(t) for t in CajaService(db).listar_cierres()]
    return ResponseRest.ok_list(cierres)