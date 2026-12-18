package ec.edu.ups.minimercado.service;

import ec.edu.ups.minimercado.dto.UsuarioRequest;
import ec.edu.ups.minimercado.dto.UsuarioResponse;
import ec.edu.ups.minimercado.dto.UsuarioUpdateRequest;

import java.util.List;

public interface UsuarioService {
    List<UsuarioResponse> listarTodos(Boolean soloActivos);
    UsuarioResponse obtenerPorId(Integer idUsuario);
    UsuarioResponse registrar(UsuarioRequest request, Integer idUsuarioActor);
    UsuarioResponse editar(Integer idUsuario, UsuarioUpdateRequest request, Integer idUsuarioActor);
    UsuarioResponse cambiarEstado(Integer idUsuario, boolean estado, Integer idUsuarioActor);
    UsuarioResponse desbloquearCuenta(Integer idUsuario, Integer idUsuarioActor);
}
