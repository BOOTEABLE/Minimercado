package ec.edu.ups.minimercado.service;

import ec.edu.ups.minimercado.dto.RolRequest;
import ec.edu.ups.minimercado.model.Rol;

import java.util.List;
import java.util.Map;

public interface RolService {
    List<Rol> listarTodos(Boolean soloActivos);
    Rol obtenerPorId(Integer idRol);
    Rol crear(RolRequest request, Integer idUsuarioActor);
    Rol actualizar(Integer idRol, RolRequest request, Integer idUsuarioActor);
    Rol actualizarPermisos(Integer idRol, Map<String, Map<String, Boolean>> permisos, Integer idUsuarioActor);
    Rol cambiarEstado(Integer idRol, boolean activo, Integer idUsuarioActor);
}
