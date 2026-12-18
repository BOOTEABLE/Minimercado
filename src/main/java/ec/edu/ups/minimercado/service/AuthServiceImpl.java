package ec.edu.ups.minimercado.service;

import ec.edu.ups.minimercado.config.JwtUtil;
import ec.edu.ups.minimercado.config.SessionActivityService;
import ec.edu.ups.minimercado.dto.LoginRequest;
import ec.edu.ups.minimercado.dto.LoginResponse;
import ec.edu.ups.minimercado.dto.UsuarioResponse;
import ec.edu.ups.minimercado.exception.ResourceNotFoundException;
import ec.edu.ups.minimercado.exception.UnauthorizedException;
import ec.edu.ups.minimercado.model.Usuario;
import ec.edu.ups.minimercado.repository.UsuarioRepository;
import io.jsonwebtoken.Claims;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;

/**
 * Servicio de autenticación y control de sesión (RF-01.03, RNF-02):
 * - Verifica contraseña cifrada con BCrypt.
 * - Bloquea automáticamente la cuenta tras 3 intentos fallidos consecutivos.
 * - Emite JWT con expiración de 15 minutos y registra la sesión para control de inactividad.
 */
@Service
public class AuthServiceImpl implements AuthService {

    private final UsuarioRepository usuarioRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtUtil jwtUtil;
    private final SessionActivityService sessionActivityService;
    private final AuditoriaService auditoriaService;
    private final int maxLoginAttempts;

    public AuthServiceImpl(UsuarioRepository usuarioRepository,
                           PasswordEncoder passwordEncoder,
                           JwtUtil jwtUtil,
                           SessionActivityService sessionActivityService,
                           AuditoriaService auditoriaService,
                           @Value("${app.security.max-login-attempts:3}") int maxLoginAttempts) {
        this.usuarioRepository = usuarioRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtUtil = jwtUtil;
        this.sessionActivityService = sessionActivityService;
        this.auditoriaService = auditoriaService;
        this.maxLoginAttempts = maxLoginAttempts;
    }

    @Override
    @Transactional(noRollbackFor = UnauthorizedException.class)
    public LoginResponse login(LoginRequest request) {
        String username = request.getUsername().trim();

        Usuario usuario = usuarioRepository.findByUsernameIgnoreCase(username).orElse(null);
        if (usuario == null) {
            auditoriaService.registrarEvento(null, "SEGURIDAD", "LOGIN_FALLIDO",
                    "Intento de inicio de sesión con usuario inexistente: '" + username + "'");
            throw new UnauthorizedException("Usuario o contraseña incorrectos", "credenciales");
        }

        if (Boolean.FALSE.equals(usuario.getEstado())) {
            auditoriaService.registrarEvento(usuario.getIdUsuario(), "SEGURIDAD", "LOGIN_RECHAZADO",
                    "Intento de acceso con cuenta inactiva: '" + usuario.getUsername() + "'");
            throw new UnauthorizedException("La cuenta se encuentra inactiva. Contacte al Administrador.", "estado");
        }

        if (Boolean.TRUE.equals(usuario.getBloqueado())) {
            auditoriaService.registrarEvento(usuario.getIdUsuario(), "SEGURIDAD", "LOGIN_BLOQUEADO",
                    "Intento de acceso sobre cuenta bloqueada: '" + usuario.getUsername() + "'");
            throw new UnauthorizedException(
                    "Cuenta bloqueada automáticamente tras " + maxLoginAttempts
                            + " intentos fallidos consecutivos. Solicite desbloqueo al Administrador.",
                    "bloqueado");
        }

        if (usuario.getRol() == null || Boolean.FALSE.equals(usuario.getRol().getActivo())) {
            throw new UnauthorizedException("El perfil asignado a esta cuenta se encuentra inactivo.", "rol");
        }

        if (!passwordEncoder.matches(request.getPassword(), usuario.getPasswordHash())) {
            usuario.incrementarIntentosFallidos(maxLoginAttempts);
            usuarioRepository.save(usuario);

            if (Boolean.TRUE.equals(usuario.getBloqueado())) {
                auditoriaService.registrarEvento(usuario.getIdUsuario(), "SEGURIDAD", "BLOQUEO_AUTOMATICO",
                        "Cuenta '" + usuario.getUsername() + "' bloqueada tras alcanzar " + maxLoginAttempts + " intentos fallidos");
                throw new UnauthorizedException(
                        "Contraseña incorrecta. La cuenta ha sido bloqueada automáticamente tras "
                                + maxLoginAttempts + " intentos fallidos consecutivos.",
                        "password");
            }

            int restantes = maxLoginAttempts - usuario.getIntentosFallidos();
            auditoriaService.registrarEvento(usuario.getIdUsuario(), "SEGURIDAD", "LOGIN_FALLIDO",
                    "Contraseña incorrecta para '" + usuario.getUsername() + "' (intento "
                            + usuario.getIntentosFallidos() + "/" + maxLoginAttempts + ")");
            throw new UnauthorizedException(
                    "Usuario o contraseña incorrectos. Intentos restantes antes del bloqueo: " + restantes,
                    "password");
        }

        // Autenticación exitosa: reiniciar contador y emitir JWT de 15 minutos
        usuario.reiniciarIntentosFallidos();
        usuarioRepository.save(usuario);

        String token = jwtUtil.generarToken(usuario.getIdUsuario(), usuario.getUsername(), usuario.getRol().getNombre());
        Claims claims = jwtUtil.parseClaims(token);
        sessionActivityService.registrarSesion(claims.getId());

        auditoriaService.registrarEvento(usuario.getIdUsuario(), "SEGURIDAD", "LOGIN_EXITOSO",
                "Inicio de sesión exitoso para '" + usuario.getUsername() + "' (rol: " + usuario.getRol().getNombre() + ")");

        long minutos = jwtUtil.getExpirationMinutes();
        return new LoginResponse(
                token,
                minutos,
                LocalDateTime.now().plusMinutes(minutos),
                UsuarioResponse.fromEntity(usuario)
        );
    }

    @Override
    @Transactional(readOnly = true)
    public UsuarioResponse obtenerPerfilActual(String username) {
        Usuario usuario = usuarioRepository.findByUsernameIgnoreCase(username)
                .orElseThrow(() -> new ResourceNotFoundException("Usuario autenticado no encontrado", "username"));
        return UsuarioResponse.fromEntity(usuario);
    }

    @Override
    @Transactional
    public void logout(String authorizationHeader, Integer idUsuario) {
        if (authorizationHeader != null && authorizationHeader.startsWith("Bearer ")) {
            String token = authorizationHeader.substring(7).trim();
            Claims claims = jwtUtil.parseClaims(token);
            sessionActivityService.revocarSesion(claims.getId());
            auditoriaService.registrarEvento(idUsuario, "SEGURIDAD", "LOGOUT",
                    "Cierre de sesión voluntario para '" + claims.getSubject() + "'");
        }
    }
}
