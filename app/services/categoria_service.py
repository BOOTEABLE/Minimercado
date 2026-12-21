from typing import Optional

from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.categoria import Categoria
from app.repositories.categoria_repository import CategoriaRepository
from app.schemas.categoria_schema import UNIDADES_MEDIDA_ESTANDAR, CategoriaRequest, CategoriaUpdateRequest, UnidadMedidaResponse
from app.services.auditoria_service import AuditoriaService


class CategoriaService:
    """Lógica de negocio de categorías y unidades estándar (RF-01.05)."""

    def __init__(self, db: Session) -> None:
        self.repository = CategoriaRepository(db)
        self.auditoria = AuditoriaService(db)

    def listar(self, solo_activas: bool = False, buscar: Optional[str] = None) -> list[Categoria]:
        return self.repository.find_all(solo_activas=solo_activas, buscar=buscar)

    def listar_unidades_medida(self) -> list[UnidadMedidaResponse]:
        """Catálogo fijo: el DDL no define una tabla independiente de unidades."""
        return [UnidadMedidaResponse.desde_codigo(codigo) for codigo in UNIDADES_MEDIDA_ESTANDAR]

    def obtener_por_id(self, id_categoria: int) -> Categoria:
        categoria = self.repository.find_by_id(id_categoria)
        if not categoria:
            raise ResourceNotFoundException(f"No existe una categoría con ID {id_categoria}", "id_categoria")
        return categoria

    def crear(self, request: CategoriaRequest, id_usuario_actor: Optional[int]) -> Categoria:
        if self.repository.find_by_nombre(request.nombre):
            raise BusinessException(f"Ya existe una categoría con el nombre: {request.nombre}", "nombre")
        guardada = self.repository.save(Categoria(nombre=request.nombre, unidad_medida=request.unidad_medida, activo=request.activo))
        self.auditoria.registrar_evento(id_usuario_actor, "CATALOGO", "CREAR_CATEGORIA", f"Se registró la categoría '{guardada.nombre}' (ID {guardada.id_categoria})")
        return guardada

    def actualizar(self, id_categoria: int, request: CategoriaUpdateRequest, id_usuario_actor: Optional[int]) -> Categoria:
        categoria = self.obtener_por_id(id_categoria)
        existente = self.repository.find_by_nombre(request.nombre)
        if existente and existente.id_categoria != id_categoria:
            raise BusinessException(f"Ya existe otra categoría con el nombre: {request.nombre}", "nombre")
        categoria.nombre, categoria.unidad_medida, categoria.activo = request.nombre, request.unidad_medida, request.activo
        actualizada = self.repository.save(categoria)
        self.auditoria.registrar_evento(id_usuario_actor, "CATALOGO", "MODIFICAR_CATEGORIA", f"Se modificó la categoría '{actualizada.nombre}' (ID {actualizada.id_categoria})")
        return actualizada

    def cambiar_estado(self, id_categoria: int, activo: bool, id_usuario_actor: Optional[int]) -> Categoria:
        categoria = self.obtener_por_id(id_categoria)
        categoria.activo = activo
        actualizada = self.repository.save(categoria)
        accion = "ACTIVAR_CATEGORIA" if activo else "INACTIVAR_CATEGORIA"
        estado = "Activa" if activo else "Inactiva"
        self.auditoria.registrar_evento(id_usuario_actor, "CATALOGO", accion, f"Se cambió el estado de la categoría '{actualizada.nombre}' (ID {actualizada.id_categoria}) a {estado}")
        return actualizada

    def inactivar(self, id_categoria: int, id_usuario_actor: Optional[int]) -> Categoria:
        """Borrado lógico; preserva categorías usadas por productos históricos."""
        return self.cambiar_estado(id_categoria, False, id_usuario_actor)
