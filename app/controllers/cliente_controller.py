from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.cliente_schema import (
    ClienteCreate,
    ClientePreferenciasResponse,
    ClienteResponse,
    ClienteUpdate,
)
from app.services.cliente_service import ClienteService

router = APIRouter(prefix="/api/clientes", tags=["Clientes"])


@router.post("", response_model=ResponseRest[ClienteResponse], status_code=201)
def crear_cliente(
    payload: ClienteCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    cliente = ClienteService(db).crear(payload, current_user.id_usuario)
    return ResponseRest.ok(ClienteResponse.model_validate(cliente))


@router.get("", response_model=ResponseRest[ClienteResponse])
def listar_clientes(
    filtro: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    items = ClienteService(db).listar(filtro)
    return ResponseRest.ok_list([ClienteResponse.model_validate(c) for c in items])


@router.get("/consumidor-final", response_model=ResponseRest[ClienteResponse])
def consumidor_final(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    cliente = ClienteService(db).obtener_o_crear_consumidor_final()
    return ResponseRest.ok(ClienteResponse.model_validate(cliente))


@router.get("/{id_cliente}", response_model=ResponseRest[ClienteResponse])
def obtener_cliente(
    id_cliente: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    cliente = ClienteService(db).obtener(id_cliente)
    return ResponseRest.ok(ClienteResponse.model_validate(cliente))


@router.put("/{id_cliente}", response_model=ResponseRest[ClienteResponse])
def actualizar_cliente(
    id_cliente: int,
    payload: ClienteUpdate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    cliente = ClienteService(db).actualizar(id_cliente, payload, current_user.id_usuario)
    return ResponseRest.ok(ClienteResponse.model_validate(cliente))


@router.get("/{id_cliente}/preferencias", response_model=ResponseRest[ClientePreferenciasResponse])
def preferencias_cliente(
    id_cliente: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    data = ClienteService(db).preferencias(id_cliente)
    return ResponseRest.ok(data)