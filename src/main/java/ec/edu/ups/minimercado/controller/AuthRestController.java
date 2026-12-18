package ec.edu.ups.minimercado.controller;

import ec.edu.ups.minimercado.config.SecurityUtils;
import ec.edu.ups.minimercado.dto.LoginRequest;
import ec.edu.ups.minimercado.dto.LoginResponse;
import ec.edu.ups.minimercado.dto.UsuarioResponse;
import ec.edu.ups.minimercado.response.ResponseRest;
import ec.edu.ups.minimercado.service.AuthService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/**
 * Controlador REST de Autenticación y Control de Sesión (RF-01.03, RNF-02).
 */
@RestController
@RequestMapping("/api/auth")
@Tag(name = "3. Autenticación y Sesión (RF-01.03, RNF-02)",
        description = "Login JWT con bloqueo al 3er intento fallido y cierre de sesión tras 15 minutos de inactividad")
public class AuthRestController {

    private final AuthService authService;

    public AuthRestController(AuthService authService) {
        this.authService = authService;
    }

    @PostMapping("/login")
    @Operation(summary = "Iniciar sesión",
            description = "Autentica al usuario verificando contraseña BCrypt. Bloquea la cuenta tras 3 intentos fallidos consecutivos y emite un JWT válido por 15 minutos.")
    public ResponseEntity<ResponseRest<LoginResponse>> login(@Valid @RequestBody LoginRequest request) {
        LoginResponse response = authService.login(request);
        return ResponseEntity.ok(ResponseRest.ok(response));
    }

    @GetMapping("/me")
    @Operation(summary = "Consultar sesión actual",
            description = "Devuelve los datos y permisos del usuario autenticado. Permite validar si la sesión sigue activa dentro de los 15 minutos.")
    public ResponseEntity<ResponseRest<UsuarioResponse>> perfilActual() {
        UsuarioResponse perfil = authService.obtenerPerfilActual(SecurityUtils.getCurrentUsername());
        return ResponseEntity.ok(ResponseRest.ok(perfil));
    }

    @PostMapping("/logout")
    @Operation(summary = "Cerrar sesión",
            description = "Revoca inmediatamente el token de sesión activo y registra el evento en la bitácora de auditoría.")
    public ResponseEntity<ResponseRest<Map<String, String>>> logout(
            @RequestHeader(value = "Authorization", required = false) String authorizationHeader) {
        authService.logout(authorizationHeader, SecurityUtils.getCurrentUserId());
        return ResponseEntity.ok(ResponseRest.ok(Map.of("mensaje", "Sesión cerrada correctamente")));
    }
}
