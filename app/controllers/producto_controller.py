from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.config.security import CurrentUser, get_current_user
from app.response.response_rest import ResponseRest
from app.schemas.producto_schema import CodigoBarrasGeneradoResponse, ProductoRequest, ProductoResponse, ProductoUpdateRequest
from app.services.producto_service import ProductoService


router = APIRouter(prefix="/api/productos", tags=["7. Catálogo: Productos y Códigos EAN-13 (RF-01.06 a RF-01.08, RF-03.11)"])


@router.get("", response_model=ResponseRest[ProductoResponse], summary="Listar productos")
def listar_productos(
    solo_activos: bool = Query(default=False, description="Si es true, devuelve únicamente productos activos"),
    id_categoria: Optional[int] = Query(default=None, gt=0, description="Filtra por categoría"),
    buscar: Optional[str] = Query(default=None, description="Busca por nombre, SKU o código de barras"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    productos = ProductoService(db).listar(solo_activos=solo_activos, id_categoria=id_categoria, buscar=buscar)
    return ResponseRest.ok_list([ProductoResponse.model_validate(producto) for producto in productos])


@router.post("/generar-codigo-barras", response_model=ResponseRest[CodigoBarrasGeneradoResponse], summary="Generar un código de barras interno EAN-13 válido")
def generar_codigo_barras(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    codigo = ProductoService(db).generar_codigo_barras_interno()
    return ResponseRest.ok(CodigoBarrasGeneradoResponse(codigo_barras=codigo))


@router.get("/{id_producto}", response_model=ResponseRest[ProductoResponse], summary="Obtener producto por ID")
def obtener_producto(
    id_producto: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok(ProductoResponse.model_validate(ProductoService(db).obtener_por_id(id_producto)))


@router.post("", response_model=ResponseRest[ProductoResponse], status_code=status.HTTP_201_CREATED, summary="Crear producto validando SKU y EAN-13 únicos")
def crear_producto(
    request: ProductoRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok(ProductoResponse.model_validate(ProductoService(db).crear(request, current_user.id_usuario)))


@router.put("/{id_producto}", response_model=ResponseRest[ProductoResponse], summary="Actualizar producto y sus códigos únicos")
def actualizar_producto(
    id_producto: int,
    request: ProductoUpdateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok(ProductoResponse.model_validate(ProductoService(db).actualizar(id_producto, request, current_user.id_usuario)))


@router.patch("/{id_producto}/estado", response_model=ResponseRest[ProductoResponse], summary="Activar o inactivar lógicamente un producto")
def cambiar_estado_producto(
    id_producto: int,
    activo: bool = Query(..., description="true = Activo, false = Inactivo"),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok(ProductoResponse.model_validate(ProductoService(db).cambiar_estado(id_producto, activo, current_user.id_usuario)))


@router.delete("/{id_producto}", response_model=ResponseRest[ProductoResponse], summary="Inactivar lógicamente un producto")
def inactivar_producto(
    id_producto: int,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    return ResponseRest.ok(ProductoResponse.model_validate(ProductoService(db).inactivar(id_producto, current_user.id_usuario)))
