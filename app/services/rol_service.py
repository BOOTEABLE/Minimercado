from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.rol import Rol
from app.repositories.rol_repository import RolRepository
from app.schemas.rol_schema import RolRequest
from app.services.auditoria_service import AuditoriaService

MODULOS_VALIDOS = {"configuracion", "proveedores", "inventario", "ventas", "caja", "clientes", "reportes"}
ACCIONES_VALIDAS = {"lectura", "creacion", "modificacion", "anulacion"}


class RolService:
    """Capa de lógica de negocio para gestión de Roles y Perfiles (RF-01.01)."""

    def __init__(self, db: Session) -> None:
        self.repository = RolRepository(db)
        self.auditoria = AuditoriaService(db)

    def listar_todos(self, solo_activos: bool = False) -> List[Rol]:
        return self.repository.find_all(solo_activos)

    def obtener_por_id(self, id_rol: int) -> Rol:
        rol = self.repository.find_by_id(id_rol)
        if not rol:
            raise ResourceNotFoundException(f"No existe un rol con ID {id_rol}", "id_rol")
        return rol

    def crear(self, request: RolRequest, id_usuario_actor: Optional[int]) -> Rol:
        nombre = request.nombre.strip()
        if self.repository.find_by_nombre_ignore_case(nombre):
            raise BusinessException(f"Ya existe un rol registrado con el nombre: {nombre}", "nombre")

        self._validar_permisos(request.permisos_json)

        rol = Rol(nombre=nombre, permisos_json=request.permisos_json, activo=request.activo)
        guardado = self.repository.save(rol)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "CONFIGURACION",
            "CREAR_ROL",
            f"Se creó el rol '{guardado.nombre}' (ID {guardado.id_rol})",
        )
        return guardado

    def actualizar(self, id_rol: int, request: RolRequest, id_usuario_actor: Optional[int]) -> Rol:
        rol = self.obtener_por_id(id_rol)
        nombre = request.nombre.strip()

        existente = self.repository.find_by_nombre_ignore_case(nombre)
        if existente and existente.id_rol != id_rol:
            raise BusinessException(f"Ya existe otro rol con el nombre: {nombre}", "nombre")

        self._validar_permisos(request.permisos_json)

        rol.nombre = nombre
        rol.permisos_json = request.permisos_json
        rol.activo = request.activo
        actualizado = self.repository.save(rol)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "CONFIGURACION",
            "MODIFICAR_ROL",
            f"Se modificó el rol '{actualizado.nombre}' (ID {actualizado.id_rol})",
        )
        return actualizado

    def actualizar_permisos(
        self,
        id_rol: int,
        permisos: Dict[str, Dict[str, bool]],
        id_usuario_actor: Optional[int],
    ) -> Rol:
        rol = self.obtener_por_id(id_rol)
        self._validar_permisos(permisos)
        rol.permisos_json = permisos
        actualizado = self.repository.save(rol)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "CONFIGURACION",
            "ACTUALIZAR_PERMISOS_ROL",
            f"Se actualizaron los permisos del rol '{actualizado.nombre}'",
        )
        return actualizado

    def cambiar_estado(self, id_rol: int, activo: bool, id_usuario_actor: Optional[int]) -> Rol:
        rol = self.obtener_por_id(id_rol)
        if not activo and rol.nombre.lower() == "administrador":
            raise BusinessException("No se puede desactivar el rol Administrador del sistema", "activo")
        rol.activo = activo
        actualizado = self.repository.save(rol)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "CONFIGURACION",
            "ACTIVAR_ROL" if activo else "DESACTIVAR_ROL",
            f"Se cambió el estado del rol '{actualizado.nombre}' a {'Activo' if activo else 'Inactivo'}",
        )
        return actualizado

    @staticmethod
    def _validar_permisos(permisos: Dict[str, Dict[str, bool]]) -> None:
        if not permisos:
            raise BusinessException("Debe especificar al menos un módulo con sus permisos", "permisos_json")
        for modulo, acciones in permisos.items():
            if modulo.lower() not in MODULOS_VALIDOS:
                raise BusinessException(
                    f"Módulo no válido: '{modulo}'. Módulos permitidos: {sorted(MODULOS_VALIDOS)}",
                    "permisos_json",
                )
            if not acciones:
                raise BusinessException(f"El módulo '{modulo}' debe definir acciones", "permisos_json")
            for accion in acciones.keys():
                if accion.lower() not in ACCIONES_VALIDAS:
                    raise BusinessException(
                        f"Acción no válida '{accion}' en módulo '{modulo}'. Permitidas: {sorted(ACCIONES_VALIDAS)}",
                        "permisos_json",
                    )
