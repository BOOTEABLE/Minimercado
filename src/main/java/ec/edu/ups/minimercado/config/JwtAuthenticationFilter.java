package ec.edu.ups.minimercado.config;

import com.fasterxml.jackson.databind.ObjectMapper;
import ec.edu.ups.minimercado.response.ResponseRest;
import io.jsonwebtoken.Claims;
import io.jsonwebtoken.ExpiredJwtException;
import io.jsonwebtoken.JwtException;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.List;

/**
 * Filtro JWT que autentica cada petición y verifica expiración / inactividad de 15 minutos.
 */
@Component
public class JwtAuthenticationFilter extends OncePerRequestFilter {

    private final JwtUtil jwtUtil;
    private final SessionActivityService sessionActivityService;
    private final ObjectMapper objectMapper;

    public JwtAuthenticationFilter(JwtUtil jwtUtil,
                                   SessionActivityService sessionActivityService,
                                   ObjectMapper objectMapper) {
        this.jwtUtil = jwtUtil;
        this.sessionActivityService = sessionActivityService;
        this.objectMapper = objectMapper;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request,
                                    HttpServletResponse response,
                                    FilterChain filterChain) throws ServletException, IOException {
        String header = request.getHeader("Authorization");
        if (header == null || !header.startsWith("Bearer ")) {
            filterChain.doFilter(request, response);
            return;
        }

        String token = header.substring(7).trim();
        try {
            Claims claims = jwtUtil.parseClaims(token);
            String jti = claims.getId();

            if (!sessionActivityService.validarYActualizarActividad(jti)) {
                escribirErrorUnauthorized(response,
                        "La sesión ha expirado por inactividad (15 minutos) o fue cerrada. Inicie sesión nuevamente.");
                return;
            }

            String username = claims.getSubject();
            Integer idUsuario = claims.get("idUsuario", Integer.class);
            String rol = claims.get("rol", String.class);
            String roleAuthority = "ROLE_" + rol.toUpperCase().replace(" ", "_");

            UsernamePasswordAuthenticationToken authentication =
                    new UsernamePasswordAuthenticationToken(
                            username,
                            null,
                            List.of(new SimpleGrantedAuthority(roleAuthority))
                    );
            authentication.setDetails(idUsuario);
            SecurityContextHolder.getContext().setAuthentication(authentication);

            filterChain.doFilter(request, response);
        } catch (ExpiredJwtException ex) {
            escribirErrorUnauthorized(response,
                    "La sesión ha expirado tras 15 minutos. Por favor inicie sesión nuevamente.");
        } catch (JwtException | IllegalArgumentException ex) {
            escribirErrorUnauthorized(response, "Token de autenticación inválido.");
        }
    }

    private void escribirErrorUnauthorized(HttpServletResponse response, String mensaje) throws IOException {
        response.setStatus(HttpStatus.UNAUTHORIZED.value());
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        response.setCharacterEncoding("UTF-8");
        ResponseRest<Object> body = ResponseRest.error(HttpStatus.UNAUTHORIZED.value(), mensaje, "authorization");
        response.getWriter().write(objectMapper.writeValueAsString(body));
    }
}
