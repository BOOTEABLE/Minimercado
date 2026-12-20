from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.pago_schema import PagoItemResponse, RegistrarPagosRequest, ResumenCobroResponse
from app.services.pago_service import PagoService

router = APIRouter(prefix="/api/pagos", tags=["Pagos"])


@router.post("/registrar", response_model=ResponseRest[ResumenCobroResponse], status_code=201)
def registrar_pagos(
    payload: RegistrarPagosRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    resumen = PagoService(db).registrar_pagos(payload, current_user.id_usuario)
    return ResponseRest.ok(resumen)


@router.get("/venta/{id_venta}", response_model=ResponseRest[PagoItemResponse])
def listar_pagos_venta(
    id_venta: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok_list(PagoService(db).obtener_pagos_venta(id_venta))