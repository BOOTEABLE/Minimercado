from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.categoria_schema import CategoriaRequest, CategoriaResponse, CategoriaUpdateRequest, UnidadMedidaResponse
from app.services.categoria_service import CategoriaService


router = APIRouter(prefix="/api/categorias", tags=["6. Catálogo: Categorías y Unidades de Medida (RF-01.05)"])


@router.get("", response_model=ResponseRest[CategoriaResponse], summary="Listar categorías")
def listar_categorias(
    solo_activas: bool = Query(default=False, description="Si es true, devuelve únicamente categorías activas"),
    buscar: Optional[str] = Query(default=None, description="Filtra por nombre de categoría"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    categorias = CategoriaService(db).listar(solo_activas=solo_activas, buscar=buscar)
    return ResponseRest.ok_list([CategoriaResponse.model_validate(categoria) for categoria in categorias])


@router.get("/unidades-medida", response_model=ResponseRest[UnidadMedidaResponse], summary="Listar unidades de medida estándar")
def listar_unidades_medida(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok_list(CategoriaService(db).listar_unidades_medida())


@router.get("/{id_categoria}", response_model=ResponseRest[CategoriaResponse], summary="Obtener categoría por ID")
def obtener_categoria(
    id_categoria: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok(CategoriaResponse.model_validate(CategoriaService(db).obtener_por_id(id_categoria)))


@router.post("", response_model=ResponseRest[CategoriaResponse], status_code=status.HTTP_201_CREATED, summary="Crear categoría con una unidad de medida estándar")
def crear_categoria(
    request: CategoriaRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok(CategoriaResponse.model_validate(CategoriaService(db).crear(request, current_user.id_usuario)))


@router.put("/{id_categoria}", response_model=ResponseRest[CategoriaResponse], summary="Actualizar categoría")
def actualizar_categoria(
    id_categoria: int,
    request: CategoriaUpdateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok(CategoriaResponse.model_validate(CategoriaService(db).actualizar(id_categoria, request, current_user.id_usuario)))


@router.patch("/{id_categoria}/estado", response_model=ResponseRest[CategoriaResponse], summary="Activar o inactivar lógicamente una categoría")
def cambiar_estado_categoria(
    id_categoria: int,
    activo: bool = Query(..., description="true = Activa, false = Inactiva"),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok(CategoriaResponse.model_validate(CategoriaService(db).cambiar_estado(id_categoria, activo, current_user.id_usuario)))


@router.delete("/{id_categoria}", response_model=ResponseRest[CategoriaResponse], summary="Inactivar lógicamente una categoría")
def inactivar_categoria(
    id_categoria: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok(CategoriaResponse.model_validate(CategoriaService(db).inactivar(id_categoria, current_user.id_usuario)))
