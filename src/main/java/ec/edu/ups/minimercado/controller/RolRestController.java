package ec.edu.ups.minimercado.controller;

import ec.edu.ups.minimercado.config.SecurityUtils;
import ec.edu.ups.minimercado.dto.RolRequest;
import ec.edu.ups.minimercado.model.Rol;
import ec.edu.ups.minimercado.response.ResponseRest;
import ec.edu.ups.minimercado.service.RolService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

/**
 * Controlador REST para la gestión de Roles y Perfiles (RF-01.01).
 */
@RestController
@RequestMapping("/api/roles")
@Tag(name = "1. Roles y Perfiles (RF-01.01)", description = "Gestión de perfiles de acceso y permisos granulares por módulo")
public class RolRestController {

    private final RolService rolService;

    public RolRestController(RolService rolService) {
        this.rolService = rolService;
    }

    @GetMapping
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Listar roles", description = "Obtiene todos los perfiles configurados o solo los activos.")
    public ResponseEntity<ResponseRest<Rol>> listar(
            @Parameter(description = "Si es true, filtra únicamente roles activos")
            @RequestParam(required = false) Boolean soloActivos) {
        List<Rol> roles = rolService.listarTodos(soloActivos);
        return ResponseEntity.ok(ResponseRest.ok(roles));
    }

    @GetMapping("/{id}")
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Obtener rol por ID", description = "Consulta el detalle y los permisos granulares de un rol.")
    public ResponseEntity<ResponseRest<Rol>> obtenerPorId(@PathVariable Integer id) {
        return ResponseEntity.ok(ResponseRest.ok(rolService.obtenerPorId(id)));
    }

    @PostMapping
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Crear rol", description = "Registra un nuevo perfil con permisos granulares por módulo (RF-01.01).")
    public ResponseEntity<ResponseRest<Rol>> crear(@Valid @RequestBody RolRequest request) {
        Rol creado = rolService.crear(request, SecurityUtils.getCurrentUserId());
        return ResponseEntity.status(HttpStatus.CREATED).body(ResponseRest.ok(creado));
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Actualizar rol", description = "Edita nombre, permisos y estado de un perfil existente.")
    public ResponseEntity<ResponseRest<Rol>> actualizar(
            @PathVariable Integer id,
            @Valid @RequestBody RolRequest request) {
        Rol actualizado = rolService.actualizar(id, request, SecurityUtils.getCurrentUserId());
        return ResponseEntity.ok(ResponseRest.ok(actualizado));
    }

    @PatchMapping("/{id}/permisos")
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Actualizar permisos por módulo",
            description = "Actualiza el mapa de permisos granulares (lectura, creacion, modificacion, anulacion) del rol.")
    public ResponseEntity<ResponseRest<Rol>> actualizarPermisos(
            @PathVariable Integer id,
            @RequestBody Map<String, Map<String, Boolean>> permisos) {
        Rol actualizado = rolService.actualizarPermisos(id, permisos, SecurityUtils.getCurrentUserId());
        return ResponseEntity.ok(ResponseRest.ok(actualizado));
    }

    @PatchMapping("/{id}/estado")
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Activar o desactivar rol", description = "Aplica activación o inactivación lógica al perfil.")
    public ResponseEntity<ResponseRest<Rol>> cambiarEstado(
            @PathVariable Integer id,
            @RequestParam boolean activo) {
        Rol actualizado = rolService.cambiarEstado(id, activo, SecurityUtils.getCurrentUserId());
        return ResponseEntity.ok(ResponseRest.ok(actualizado));
    }
}
