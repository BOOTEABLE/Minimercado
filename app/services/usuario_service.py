import re
from typing import List, Optional
from sqlalchemy.orm import Session

from app.config.security import hash_password
from app.exceptions.app_exceptions import BusinessException, ResourceNotFoundException
from app.models.usuario import Usuario
from app.repositories.rol_repository import RolRepository
from app.repositories.usuario_repository import UsuarioRepository
from app.schemas.usuario_schema import UsuarioCreateRequest, UsuarioResponse, UsuarioUpdateRequest
from app.services.auditoria_service import AuditoriaService
from app.utils.identificacion_validator import es_cedula_valida

PASSWORD_REGEX = re.compile(r"^(?=.*[A-Za-z])(?=.*\d).{8,}$")


class UsuarioService:
    """Capa de lógica de negocio para gestión de Usuarios (RF-01.02, RNF-02)."""

    def __init__(self, db: Session) -> None:
        self.repository = UsuarioRepository(db)
        self.rol_repository = RolRepository(db)
        self.auditoria = AuditoriaService(db)

    def listar_todos(self, solo_activos: bool = False) -> List[UsuarioResponse]:
        return [UsuarioResponse.from_entity(u) for u in self.repository.find_all(solo_activos)]

    def obtener_por_id(self, id_usuario: int) -> UsuarioResponse:
        usuario = self._buscar_entidad(id_usuario)
        return UsuarioResponse.from_entity(usuario)

    def registrar(self, request: UsuarioCreateRequest, id_usuario_actor: Optional[int]) -> UsuarioResponse:
        cedula = request.cedula.strip()
        username = request.username.strip()

        if not es_cedula_valida(cedula):
            raise BusinessException("La cédula ecuatoriana de 10 dígitos no es válida", "cedula")
        if self.repository.find_by_cedula(cedula):
            raise BusinessException(f"Ya existe un usuario registrado con la cédula {cedula}", "cedula")
        if self.repository.find_by_username_ignore_case(username):
            raise BusinessException(f"El nombre de usuario '{username}' ya se encuentra registrado", "username")
        if not PASSWORD_REGEX.match(request.password):
            raise BusinessException(
                "La contraseña debe tener mínimo 8 caracteres alfanuméricos (al menos una letra y un número)",
                "password",
            )

        rol = self.rol_repository.find_by_id(request.id_rol)
        if not rol:
            raise ResourceNotFoundException(f"No existe un rol con ID {request.id_rol}", "id_rol")
        if not rol.activo:
            raise BusinessException(f"No se puede asignar un rol inactivo ({rol.nombre})", "id_rol")

        usuario = Usuario(
            id_rol=rol.id_rol,
            cedula=cedula,
            nombres_completos=request.nombres_completos.strip(),
            username=username,
            password_hash=hash_password(request.password),
            intentos_fallidos=0,
            bloqueado=False,
            estado=request.estado,
        )
        guardado = self.repository.save(usuario)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "CONFIGURACION",
            "REGISTRAR_USUARIO",
            f"Se registró el usuario '{guardado.username}' (cédula {guardado.cedula}) con rol {rol.nombre}",
        )
        return UsuarioResponse.from_entity(guardado)

    def editar(self, id_usuario: int, request: UsuarioUpdateRequest, id_usuario_actor: Optional[int]) -> UsuarioResponse:
        usuario = self._buscar_entidad(id_usuario)
        cedula = request.cedula.strip()
        username = request.username.strip()

        if not es_cedula_valida(cedula):
            raise BusinessException("La cédula ecuatoriana de 10 dígitos no es válida", "cedula")

        existente_ced = self.repository.find_by_cedula(cedula)
        if existente_ced and existente_ced.id_usuario != id_usuario:
            raise BusinessException(f"La cédula {cedula} ya pertenece a otro usuario", "cedula")

        existente_user = self.repository.find_by_username_ignore_case(username)
        if existente_user and existente_user.id_usuario != id_usuario:
            raise BusinessException(f"El nombre de usuario '{username}' ya pertenece a otro usuario", "username")

        rol = self.rol_repository.find_by_id(request.id_rol)
        if not rol:
            raise ResourceNotFoundException(f"No existe un rol con ID {request.id_rol}", "id_rol")
        if not rol.activo:
            raise BusinessException(f"No se puede asignar un rol inactivo ({rol.nombre})", "id_rol")

        usuario.id_rol = rol.id_rol
        usuario.cedula = cedula
        usuario.nombres_completos = request.nombres_completos.strip()
        usuario.username = username

        if request.password and request.password.strip():
            if not PASSWORD_REGEX.match(request.password):
                raise BusinessException(
                    "La contraseña debe tener mínimo 8 caracteres alfanuméricos (al menos una letra y un número)",
                    "password",
                )
            usuario.password_hash = hash_password(request.password)

        if request.estado is not None:
            usuario.estado = request.estado

        actualizado = self.repository.save(usuario)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "CONFIGURACION",
            "EDITAR_USUARIO",
            f"Se actualizó el usuario '{actualizado.username}' (ID {actualizado.id_usuario})",
        )
        return UsuarioResponse.from_entity(actualizado)

    def cambiar_estado(self, id_usuario: int, estado: bool, id_usuario_actor: Optional[int]) -> UsuarioResponse:
        usuario = self._buscar_entidad(id_usuario)
        usuario.estado = estado
        actualizado = self.repository.save(usuario)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "CONFIGURACION",
            "ACTIVAR_USUARIO" if estado else "INACTIVAR_USUARIO",
            f"Se cambió el estado del usuario '{actualizado.username}' a {'Activo' if estado else 'Inactivo'}",
        )
        return UsuarioResponse.from_entity(actualizado)

    def desbloquear_cuenta(self, id_usuario: int, id_usuario_actor: Optional[int]) -> UsuarioResponse:
        usuario = self._buscar_entidad(id_usuario)
        usuario.desbloquear_cuenta()
        actualizado = self.repository.save(usuario)
        self.auditoria.registrar_evento(
            id_usuario_actor,
            "SEGURIDAD",
            "DESBLOQUEAR_USUARIO",
            f"Se desbloqueó la cuenta del usuario '{actualizado.username}' y se reiniciaron los intentos fallidos",
        )
        return UsuarioResponse.from_entity(actualizado)

    def _buscar_entidad(self, id_usuario: int) -> Usuario:
        usuario = self.repository.find_by_id(id_usuario)
        if not usuario:
            raise ResourceNotFoundException(f"No existe un usuario con ID {id_usuario}", "id_usuario")
        return usuario
