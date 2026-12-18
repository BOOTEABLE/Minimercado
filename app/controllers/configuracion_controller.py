from typing import Dict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user, require_admin
from app.response.response_rest import ResponseRest
from app.schemas.configuracion_schema import (
    ConfiguracionResponse,
    EstablecimientoRequest,
    ImpuestosRequest,
    SecuencialesRequest,
    UmbralesRequest,
)
from app.services.configuracion_service import ConfiguracionService

router = APIRouter(prefix="/api/configuracion", tags=["5. Parámetros Generales (RF-01.09 al RF-01.12)"])


@router.get("", response_model=ResponseRest[ConfiguracionResponse], summary="Obtener configuración general vigente")
def obtener_configuracion(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    config = ConfiguracionService(db).obtener_configuracion()
    return ResponseRest.ok(ConfiguracionResponse.model_validate(config))


@router.put(
    "/establecimiento",
    response_model=ResponseRest[ConfiguracionResponse],
    summary="Actualizar datos del establecimiento (RF-01.09 — valida RUC 13 dígitos)",
)
def actualizar_establecimiento(
    request: EstablecimientoRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_admin),
):
    config = ConfiguracionService(db).actualizar_establecimiento(request, current_user.id_usuario)
    return ResponseRest.ok(ConfiguracionResponse.model_validate(config))


@router.put(
    "/impuestos",
    response_model=ResponseRest[ConfiguracionResponse],
    summary="Actualizar impuestos IVA 15%/0% y moneda USD (RF-01.10)",
)
def actualizar_impuestos(
    request: ImpuestosRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_admin),
):
    config = ConfiguracionService(db).actualizar_impuestos(request, current_user.id_usuario)
    return ResponseRest.ok(ConfiguracionResponse.model_validate(config))


@router.put(
    "/secuenciales",
    response_model=ResponseRest[ConfiguracionResponse],
    summary="Actualizar secuenciales y textos de ticket (RF-01.11)",
)
def actualizar_secuenciales(
    request: SecuencialesRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_admin),
):
    config = ConfiguracionService(db).actualizar_secuenciales(request, current_user.id_usuario)
    return ResponseRest.ok(ConfiguracionResponse.model_validate(config))


@router.post(
    "/secuenciales/{tipo}/siguiente",
    response_model=ResponseRest[Dict[str, str]],
    summary="Generar siguiente secuencial atómico (VENTA, ORDEN_COMPRA o CIERRE_CAJA)",
)
def siguiente_secuencial(
    tipo: str,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    secuencial = ConfiguracionService(db).generar_siguiente_secuencial(tipo)
    return ResponseRest.ok({"tipo": tipo.upper(), "secuencial": secuencial})


@router.put(
    "/umbrales",
    response_model=ResponseRest[ConfiguracionResponse],
    summary="Actualizar umbrales globales de stock bajo y caducidad (RF-01.12)",
)
def actualizar_umbrales(
    request: UmbralesRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_admin),
):
    config = ConfiguracionService(db).actualizar_umbrales(request, current_user.id_usuario)
    return ResponseRest.ok(ConfiguracionResponse.model_validate(config))
