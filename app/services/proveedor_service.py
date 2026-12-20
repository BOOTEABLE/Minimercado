from typing import List, Optional
from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.proveedor import Proveedor
from app.repositories.proveedor_repository import ProveedorRepository
from app.schemas.proveedor_schema import ProveedorRequest, ProveedorUpdateRequest
from app.services.auditoria_service import AuditoriaService
from app.utils.identificacion_validator import es_ruc_valido


class ProveedorService:
    """Capa de lógica de negocio para gestión de Proveedores (RF-02.01 al RF-02.03)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = ProveedorRepository(db)
        self.auditoria = AuditoriaService(db)

    def listar(self, solo_activos: bool = False, buscar: Optional[str] = None) -> List[Proveedor]:
        return self.repository.find_all(solo_activos=solo_activos, buscar=buscar)

    def obtener_por_id(self, id_proveedor: int) -> Proveedor:
        proveedor = self.repository.find_by_id(id_proveedor)
        if not proveedor:
            raise ResourceNotFoundException(
                f"No existe un proveedor con ID {id_proveedor}",
                "id_proveedor",
            )
        return proveedor

    def crear(self, request: ProveedorRequest, id_usuario_actor: Optional[int]) -> Proveedor:
        ruc = request.ruc.strip()
        if not es_ruc_valido(ruc):
            raise BusinessException("El RUC ecuatoriano de 13 dígitos no es válido", "ruc")

        if self.repository.find_by_ruc(ruc):
            raise BusinessException(f"Ya existe un proveedor registrado con el RUC: {ruc}", "ruc")

        proveedor = Proveedor(
            ruc=ruc,
            razon_social=request.razon_social.strip(),
            condicion_pago=request.condicion_pago.strip(),
            activo=request.activo,
        )
        guardado = self.repository.save(proveedor)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "PROVEEDORES",
            "CREAR_PROVEEDOR",
            f"Se registró el proveedor '{guardado.razon_social}' (RUC {guardado.ruc}, ID {guardado.id_proveedor})",
        )
        return guardado

    def actualizar(
        self,
        id_proveedor: int,
        request: ProveedorUpdateRequest,
        id_usuario_actor: Optional[int],
    ) -> Proveedor:
        proveedor = self.obtener_por_id(id_proveedor)
        ruc = request.ruc.strip()
        if not es_ruc_valido(ruc):
            raise BusinessException("El RUC ecuatoriano de 13 dígitos no es válido", "ruc")

        existente = self.repository.find_by_ruc(ruc)
        if existente and existente.id_proveedor != id_proveedor:
            raise BusinessException(f"Ya existe otro proveedor registrado con el RUC: {ruc}", "ruc")

        proveedor.ruc = ruc
        proveedor.razon_social = request.razon_social.strip()
        proveedor.condicion_pago = request.condicion_pago.strip()
        proveedor.activo = request.activo
        actualizado = self.repository.save(proveedor)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "PROVEEDORES",
            "MODIFICAR_PROVEEDOR",
            f"Se modificó el proveedor '{actualizado.razon_social}' (RUC {actualizado.ruc}, ID {actualizado.id_proveedor})",
        )
        return actualizado

    def cambiar_estado(self, id_proveedor: int, activo: bool, id_usuario_actor: Optional[int]) -> Proveedor:
        proveedor = self.obtener_por_id(id_proveedor)
        proveedor.activo = activo
        actualizado = self.repository.save(proveedor)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "PROVEEDORES",
            "ACTIVAR_PROVEEDOR" if activo else "INACTIVAR_PROVEEDOR",
            f"Se cambió el estado del proveedor '{actualizado.razon_social}' (ID {actualizado.id_proveedor}) a {'Activo' if activo else 'Inactivo'}",
        )
        return actualizado

    def inactivar(self, id_proveedor: int, id_usuario_actor: Optional[int]) -> Proveedor:
        """Inactivación lógica del proveedor preservando integridad histórica (RF-02.03)."""
        return self.cambiar_estado(id_proveedor, False, id_usuario_actor)
