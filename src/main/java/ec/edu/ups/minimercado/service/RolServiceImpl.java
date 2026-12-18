package ec.edu.ups.minimercado.service;

import ec.edu.ups.minimercado.dto.RolRequest;
import ec.edu.ups.minimercado.exception.BusinessException;
import ec.edu.ups.minimercado.exception.ResourceNotFoundException;
import ec.edu.ups.minimercado.model.Rol;
import ec.edu.ups.minimercado.repository.RolRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Implementación de lógica de negocio para Roles y Perfiles (RF-01.01).
 */
@Service
public class RolServiceImpl implements RolService {

    private static final Set<String> MODULOS_VALIDOS = Set.of(
            "configuracion", "proveedores", "inventario", "ventas", "caja", "clientes", "reportes"
    );
    private static final Set<String> ACCIONES_VALIDAS = Set.of(
            "lectura", "creacion", "modificacion", "anulacion"
    );

    private final RolRepository rolRepository;
    private final AuditoriaService auditoriaService;

    public RolServiceImpl(RolRepository rolRepository, AuditoriaService auditoriaService) {
        this.rolRepository = rolRepository;
        this.auditoriaService = auditoriaService;
    }

    @Override
    @Transactional(readOnly = true)
    public List<Rol> listarTodos(Boolean soloActivos) {
        if (Boolean.TRUE.equals(soloActivos)) {
            return rolRepository.findByActivoTrue();
        }
        return rolRepository.findAll();
    }

    @Override
    @Transactional(readOnly = true)
    public Rol obtenerPorId(Integer idRol) {
        return rolRepository.findById(idRol)
                .orElseThrow(() -> new ResourceNotFoundException("No existe un rol con ID " + idRol, "idRol"));
    }

    @Override
    @Transactional
    public Rol crear(RolRequest request, Integer idUsuarioActor) {
        String nombreLimpio = request.getNombre().trim();
        if (rolRepository.existsByNombreIgnoreCase(nombreLimpio)) {
            throw new BusinessException("Ya existe un rol registrado con el nombre: " + nombreLimpio, "nombre");
        }
        validarEstructuraPermisos(request.getPermisos());

        Rol rol = new Rol();
        rol.setNombre(nombreLimpio);
        rol.setPermisos(request.getPermisos());
        rol.setActivo(request.getActivo() != null ? request.getActivo() : true);

        Rol guardado = rolRepository.save(rol);
        auditoriaService.registrarEvento(idUsuarioActor, "CONFIGURACION",
                "CREAR_ROL", "Se creó el rol '" + guardado.getNombre() + "' (ID " + guardado.getIdRol() + ")");
        return guardado;
    }

    @Override
    @Transactional
    public Rol actualizar(Integer idRol, RolRequest request, Integer idUsuarioActor) {
        Rol rol = obtenerPorId(idRol);
        String nombreLimpio = request.getNombre().trim();

        rolRepository.findByNombreIgnoreCase(nombreLimpio).ifPresent(existente -> {
            if (!existente.getIdRol().equals(idRol)) {
                throw new BusinessException("Ya existe otro rol con el nombre: " + nombreLimpio, "nombre");
            }
        });

        validarEstructuraPermisos(request.getPermisos());

        rol.setNombre(nombreLimpio);
        rol.setPermisos(request.getPermisos());
        if (request.getActivo() != null) {
            rol.setActivo(request.getActivo());
        }

        Rol actualizado = rolRepository.save(rol);
        auditoriaService.registrarEvento(idUsuarioActor, "CONFIGURACION",
                "MODIFICAR_ROL", "Se modificó el rol '" + actualizado.getNombre() + "' (ID " + actualizado.getIdRol() + ")");
        return actualizado;
    }

    @Override
    @Transactional
    public Rol actualizarPermisos(Integer idRol, Map<String, Map<String, Boolean>> permisos, Integer idUsuarioActor) {
        Rol rol = obtenerPorId(idRol);
        validarEstructuraPermisos(permisos);
        rol.setPermisos(permisos);

        Rol actualizado = rolRepository.save(rol);
        auditoriaService.registrarEvento(idUsuarioActor, "CONFIGURACION",
                "ACTUALIZAR_PERMISOS_ROL", "Se actualizaron los permisos del rol '" + actualizado.getNombre() + "'");
        return actualizado;
    }

    @Override
    @Transactional
    public Rol cambiarEstado(Integer idRol, boolean activo, Integer idUsuarioActor) {
        Rol rol = obtenerPorId(idRol);
        if (!activo && "Administrador".equalsIgnoreCase(rol.getNombre())) {
            throw new BusinessException("No se puede desactivar el rol Administrador del sistema", "activo");
        }
        rol.setActivo(activo);
        Rol actualizado = rolRepository.save(rol);
        auditoriaService.registrarEvento(idUsuarioActor, "CONFIGURACION",
                activo ? "ACTIVAR_ROL" : "DESACTIVAR_ROL",
                "Se cambió el estado del rol '" + actualizado.getNombre() + "' a " + (activo ? "Activo" : "Inactivo"));
        return actualizado;
    }

    private void validarEstructuraPermisos(Map<String, Map<String, Boolean>> permisos) {
        if (permisos == null || permisos.isEmpty()) {
            throw new BusinessException("Debe especificar al menos un módulo con sus permisos", "permisos");
        }
        for (Map.Entry<String, Map<String, Boolean>> entry : permisos.entrySet()) {
            String modulo = entry.getKey().toLowerCase();
            if (!MODULOS_VALIDOS.contains(modulo)) {
                throw new BusinessException(
                        "Módulo no válido: '" + entry.getKey() + "'. Módulos permitidos: " + MODULOS_VALIDOS,
                        "permisos");
            }
            Map<String, Boolean> acciones = entry.getValue();
            if (acciones == null || acciones.isEmpty()) {
                throw new BusinessException("El módulo '" + modulo + "' debe definir acciones", "permisos");
            }
            for (String accion : acciones.keySet()) {
                if (!ACCIONES_VALIDAS.contains(accion.toLowerCase())) {
                    throw new BusinessException(
                            "Acción no válida '" + accion + "' en módulo '" + modulo
                                    + "'. Acciones permitidas: " + ACCIONES_VALIDAS,
                            "permisos");
                }
            }
        }
    }
}
