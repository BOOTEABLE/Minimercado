package ec.edu.ups.minimercado.controller;

import ec.edu.ups.minimercado.config.SecurityUtils;
import ec.edu.ups.minimercado.dto.UsuarioRequest;
import ec.edu.ups.minimercado.dto.UsuarioResponse;
import ec.edu.ups.minimercado.dto.UsuarioUpdateRequest;
import ec.edu.ups.minimercado.response.ResponseRest;
import ec.edu.ups.minimercado.service.UsuarioService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * Controlador REST para registro y administración de Usuarios (RF-01.02, RNF-02).
 */
@RestController
@RequestMapping("/api/usuarios")
@Tag(name = "2. Usuarios (RF-01.02, RNF-02)", description = "Registro, edición, activación y desbloqueo de cuentas con validación de cédula y BCrypt")
public class UsuarioRestController {

    private final UsuarioService usuarioService;

    public UsuarioRestController(UsuarioService usuarioService) {
        this.usuarioService = usuarioService;
    }

    @GetMapping
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Listar usuarios", description = "Devuelve todos los usuarios o solo los activos (sin exponer contraseñas).")
    public ResponseEntity<ResponseRest<UsuarioResponse>> listar(
            @Parameter(description = "Si es true, devuelve únicamente usuarios activos")
            @RequestParam(required = false) Boolean soloActivos) {
        List<UsuarioResponse> usuarios = usuarioService.listarTodos(soloActivos);
        return ResponseEntity.ok(ResponseRest.ok(usuarios));
    }

    @GetMapping("/{id}")
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Obtener usuario por ID", description = "Consulta los datos de un usuario específico.")
    public ResponseEntity<ResponseRest<UsuarioResponse>> obtenerPorId(@PathVariable Integer id) {
        return ResponseEntity.ok(ResponseRest.ok(usuarioService.obtenerPorId(id)));
    }

    @PostMapping
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Registrar usuario",
            description = "Crea una cuenta de usuario validando cédula ecuatoriana de 10 dígitos, unicidad y cifrando la contraseña con BCrypt (RF-01.02, RNF-02).")
    public ResponseEntity<ResponseRest<UsuarioResponse>> registrar(@Valid @RequestBody UsuarioRequest request) {
        UsuarioResponse creado = usuarioService.registrar(request, SecurityUtils.getCurrentUserId());
        return ResponseEntity.status(HttpStatus.CREATED).body(ResponseRest.ok(creado));
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Editar usuario",
            description = "Actualiza datos, rol, estado y opcionalmente contraseña (cifrada con BCrypt) de un usuario.")
    public ResponseEntity<ResponseRest<UsuarioResponse>> editar(
            @PathVariable Integer id,
            @Valid @RequestBody UsuarioUpdateRequest request) {
        UsuarioResponse actualizado = usuarioService.editar(id, request, SecurityUtils.getCurrentUserId());
        return ResponseEntity.ok(ResponseRest.ok(actualizado));
    }

    @PatchMapping("/{id}/estado")
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Activar o inactivar usuario", description = "Aplica cambio de estado lógico (Activo / Inactivo).")
    public ResponseEntity<ResponseRest<UsuarioResponse>> cambiarEstado(
            @PathVariable Integer id,
            @RequestParam boolean estado) {
        UsuarioResponse actualizado = usuarioService.cambiarEstado(id, estado, SecurityUtils.getCurrentUserId());
        return ResponseEntity.ok(ResponseRest.ok(actualizado));
    }

    @PatchMapping("/{id}/desbloquear")
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Desbloquear cuenta de usuario",
            description = "Desbloquea una cuenta bloqueada tras 3 intentos fallidos de inicio de sesión y reinicia el contador.")
    public ResponseEntity<ResponseRest<UsuarioResponse>> desbloquear(@PathVariable Integer id) {
        UsuarioResponse actualizado = usuarioService.desbloquearCuenta(id, SecurityUtils.getCurrentUserId());
        return ResponseEntity.ok(ResponseRest.ok(actualizado));
    }
}
