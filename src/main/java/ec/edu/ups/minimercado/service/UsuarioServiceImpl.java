package ec.edu.ups.minimercado.service;

import ec.edu.ups.minimercado.dto.UsuarioRequest;
import ec.edu.ups.minimercado.dto.UsuarioResponse;
import ec.edu.ups.minimercado.dto.UsuarioUpdateRequest;
import ec.edu.ups.minimercado.exception.BusinessException;
import ec.edu.ups.minimercado.exception.ResourceNotFoundException;
import ec.edu.ups.minimercado.model.Rol;
import ec.edu.ups.minimercado.model.Usuario;
import ec.edu.ups.minimercado.repository.RolRepository;
import ec.edu.ups.minimercado.repository.UsuarioRepository;
import ec.edu.ups.minimercado.util.IdentificacionValidator;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

/**
 * Implementación de lógica de negocio para gestión de Usuarios (RF-01.02, RNF-02).
 */
@Service
public class UsuarioServiceImpl implements UsuarioService {

    private static final String PASSWORD_REGEX = "^(?=.*[A-Za-z])(?=.*\\d).{8,}$";

    private final UsuarioRepository usuarioRepository;
    private final RolRepository rolRepository;
    private final PasswordEncoder passwordEncoder;
    private final AuditoriaService auditoriaService;

    public UsuarioServiceImpl(UsuarioRepository usuarioRepository,
                              RolRepository rolRepository,
                              PasswordEncoder passwordEncoder,
                              AuditoriaService auditoriaService) {
        this.usuarioRepository = usuarioRepository;
        this.rolRepository = rolRepository;
        this.passwordEncoder = passwordEncoder;
        this.auditoriaService = auditoriaService;
    }

    @Override
    @Transactional(readOnly = true)
    public List<UsuarioResponse> listarTodos(Boolean soloActivos) {
        List<Usuario> usuarios = Boolean.TRUE.equals(soloActivos)
                ? usuarioRepository.findByEstadoTrue()
                : usuarioRepository.findAll();
        return usuarios.stream().map(UsuarioResponse::fromEntity).toList();
    }

    @Override
    @Transactional(readOnly = true)
    public UsuarioResponse obtenerPorId(Integer idUsuario) {
        Usuario usuario = buscarEntidadPorId(idUsuario);
        return UsuarioResponse.fromEntity(usuario);
    }

    @Override
    @Transactional
    public UsuarioResponse registrar(UsuarioRequest request, Integer idUsuarioActor) {
        String cedula = request.getCedula().trim();
        String username = request.getUsername().trim();

        if (!IdentificacionValidator.esCedulaValida(cedula)) {
            throw new BusinessException("La cédula ecuatoriana de 10 dígitos no es válida", "cedula");
        }
        if (usuarioRepository.existsByCedula(cedula)) {
            throw new BusinessException("Ya existe un usuario registrado con la cédula " + cedula, "cedula");
        }
        if (usuarioRepository.existsByUsernameIgnoreCase(username)) {
            throw new BusinessException("El nombre de usuario '" + username + "' ya se encuentra registrado", "username");
        }

        Rol rol = rolRepository.findById(request.getIdRol())
                .orElseThrow(() -> new ResourceNotFoundException("No existe un rol con ID " + request.getIdRol(), "idRol"));
        if (Boolean.FALSE.equals(rol.getActivo())) {
            throw new BusinessException("No se puede asignar un rol inactivo (" + rol.getNombre() + ")", "idRol");
        }

        Usuario usuario = new Usuario();
        usuario.setRol(rol);
        usuario.setCedula(cedula);
        usuario.setNombresCompletos(request.getNombresCompletos().trim());
        usuario.setUsername(username);
        usuario.setPasswordHash(passwordEncoder.encode(request.getPassword()));
        usuario.setIntentosFallidos(0);
        usuario.setBloqueado(false);
        usuario.setEstado(request.getEstado() != null ? request.getEstado() : true);

        Usuario guardado = usuarioRepository.save(usuario);
        auditoriaService.registrarEvento(idUsuarioActor, "CONFIGURACION",
                "REGISTRAR_USUARIO",
                "Se registró el usuario '" + guardado.getUsername() + "' (cédula " + guardado.getCedula()
                        + ") con rol " + rol.getNombre());
        return UsuarioResponse.fromEntity(guardado);
    }

    @Override
    @Transactional
    public UsuarioResponse editar(Integer idUsuario, UsuarioUpdateRequest request, Integer idUsuarioActor) {
        Usuario usuario = buscarEntidadPorId(idUsuario);
        String cedula = request.getCedula().trim();
        String username = request.getUsername().trim();

        if (!IdentificacionValidator.esCedulaValida(cedula)) {
            throw new BusinessException("La cédula ecuatoriana de 10 dígitos no es válida", "cedula");
        }

        usuarioRepository.findByCedula(cedula).ifPresent(existente -> {
            if (!existente.getIdUsuario().equals(idUsuario)) {
                throw new BusinessException("La cédula " + cedula + " ya pertenece a otro usuario", "cedula");
            }
        });

        usuarioRepository.findByUsernameIgnoreCase(username).ifPresent(existente -> {
            if (!existente.getIdUsuario().equals(idUsuario)) {
                throw new BusinessException("El nombre de usuario '" + username + "' ya pertenece a otro usuario", "username");
            }
        });

        Rol rol = rolRepository.findById(request.getIdRol())
                .orElseThrow(() -> new ResourceNotFoundException("No existe un rol con ID " + request.getIdRol(), "idRol"));
        if (Boolean.FALSE.equals(rol.getActivo())) {
            throw new BusinessException("No se puede asignar un rol inactivo (" + rol.getNombre() + ")", "idRol");
        }

        usuario.setRol(rol);
        usuario.setCedula(cedula);
        usuario.setNombresCompletos(request.getNombresCompletos().trim());
        usuario.setUsername(username);

        if (request.getPassword() != null && !request.getPassword().isBlank()) {
            if (!request.getPassword().matches(PASSWORD_REGEX)) {
                throw new BusinessException(
                        "La contraseña debe tener mínimo 8 caracteres alfanuméricos (al menos una letra y un número)",
                        "password");
            }
            usuario.setPasswordHash(passwordEncoder.encode(request.getPassword()));
        }

        if (request.getEstado() != null) {
            usuario.setEstado(request.getEstado());
        }

        Usuario actualizado = usuarioRepository.save(usuario);
        auditoriaService.registrarEvento(idUsuarioActor, "CONFIGURACION",
                "EDITAR_USUARIO",
                "Se actualizó el usuario '" + actualizado.getUsername() + "' (ID " + actualizado.getIdUsuario() + ")");
        return UsuarioResponse.fromEntity(actualizado);
    }

    @Override
    @Transactional
    public UsuarioResponse cambiarEstado(Integer idUsuario, boolean estado, Integer idUsuarioActor) {
        Usuario usuario = buscarEntidadPorId(idUsuario);
        usuario.setEstado(estado);
        Usuario actualizado = usuarioRepository.save(usuario);
        auditoriaService.registrarEvento(idUsuarioActor, "CONFIGURACION",
                estado ? "ACTIVAR_USUARIO" : "INACTIVAR_USUARIO",
                "Se cambió el estado del usuario '" + actualizado.getUsername() + "' a " + (estado ? "Activo" : "Inactivo"));
        return UsuarioResponse.fromEntity(actualizado);
    }

    @Override
    @Transactional
    public UsuarioResponse desbloquearCuenta(Integer idUsuario, Integer idUsuarioActor) {
        Usuario usuario = buscarEntidadPorId(idUsuario);
        usuario.desbloquearCuenta();
        Usuario actualizado = usuarioRepository.save(usuario);
        auditoriaService.registrarEvento(idUsuarioActor, "SEGURIDAD",
                "DESBLOQUEAR_USUARIO",
                "Se desbloqueó la cuenta del usuario '" + actualizado.getUsername() + "' y se reiniciaron los intentos fallidos");
        return UsuarioResponse.fromEntity(actualizado);
    }

    private Usuario buscarEntidadPorId(Integer idUsuario) {
        return usuarioRepository.findById(idUsuario)
                .orElseThrow(() -> new ResourceNotFoundException("No existe un usuario con ID " + idUsuario, "idUsuario"));
    }
}
