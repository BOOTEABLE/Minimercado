from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user, require_admin
from app.response.response_rest import ResponseRest
from app.schemas.kardex_schema import AjusteInventarioRequest, MovimientoKardexRequest, MovimientoKardexResponse, TomaFisicaRequest, TomaFisicaResponse
from app.services.kardex_service import KardexService


router = APIRouter(prefix="/api/kardex", tags=["9. Inventario: Kardex y Toma Física (RF-03.02, RF-03.04 a RF-03.06)"])


@router.get("/productos/{id_producto}/movimientos", response_model=ResponseRest[MovimientoKardexResponse], summary="Consultar historial Kardex de un producto")
def listar_movimientos(
    id_producto: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    movimientos = KardexService(db).listar_movimientos(id_producto)
    return ResponseRest.ok_list([MovimientoKardexResponse.model_validate(movimiento) for movimiento in movimientos])


@router.post("/movimientos", response_model=ResponseRest[MovimientoKardexResponse], status_code=status.HTTP_201_CREATED, summary="Registrar entrada o salida de inventario sin permitir saldo negativo")
def registrar_movimiento(
    request: MovimientoKardexRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    movimiento = KardexService(db).registrar_movimiento(request, current_user.id_usuario)
    return ResponseRest.ok(MovimientoKardexResponse.model_validate(movimiento))


@router.post("/toma-fisica", response_model=ResponseRest[TomaFisicaResponse], summary="Comparar conteo físico contra stock del sistema")
def toma_fisica(
    request: TomaFisicaRequest,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok(KardexService(db).toma_fisica(request))


@router.post("/ajustes", response_model=ResponseRest[MovimientoKardexResponse], status_code=status.HTTP_201_CREATED, summary="Aplicar ajuste por toma física autorizado únicamente para Administrador")
def ajustar_inventario(
    request: AjusteInventarioRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_admin),
):
    movimiento = KardexService(db).ajustar_por_toma_fisica(request, current_user.id_usuario)
    return ResponseRest.ok(MovimientoKardexResponse.model_validate(movimiento))
