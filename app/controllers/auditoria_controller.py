from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user, require_admin
from app.response.response_rest import ResponseRest
from app.schemas.auditoria_schema import AuditoriaCreateRequest, AuditoriaResponse
from app.services.auditoria_service import AuditoriaService

router = APIRouter(prefix="/api/auditoria", tags=["4. Bitácora de Auditoría (RF-01.04)"])


@router.get("", response_model=ResponseRest[AuditoriaResponse], summary="Consultar bitácora inmutable de auditoría")
def consultar_auditoria(
    id_usuario: Optional[int] = Query(default=None, description="Filtrar por ID de usuario"),
    modulo: Optional[str] = Query(default=None, description="Filtrar por módulo (CONFIGURACION, SEGURIDAD, VENTAS, etc.)"),
    desde: Optional[datetime] = Query(default=None, description="Fecha/hora inicial ISO"),
    hasta: Optional[datetime] = Query(default=None, description="Fecha/hora final ISO"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    logs = AuditoriaService(db).consultar(id_usuario, modulo, desde, hasta)
    return ResponseRest.ok_list([AuditoriaResponse.model_validate(log) for log in logs])


@router.post(
    "",
    response_model=ResponseRest[AuditoriaResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Registrar evento crítico en bitácora",
)
def registrar_auditoria(
    request: AuditoriaCreateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    log = AuditoriaService(db).registrar_evento(
        current_user.id_usuario,
        request.modulo,
        request.accion,
        request.detalle,
    )
    return ResponseRest.ok(AuditoriaResponse.model_validate(log))
