package ec.edu.ups.minimercado.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.time.Instant;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Controla la actividad de sesiones activas para aplicar cierre por inactividad a los 15 minutos
 * y revocación inmediata al cerrar sesión (RF-01.03, RNF-02).
 */
@Service
public class SessionActivityService {

    private final Map<String, Instant> sesionesActivas = new ConcurrentHashMap<>();
    private final long timeoutMinutes;

    public SessionActivityService(@Value("${app.security.jwt.expiration-minutes:15}") long timeoutMinutes) {
        this.timeoutMinutes = timeoutMinutes;
    }

    public void registrarSesion(String jti) {
        sesionesActivas.put(jti, Instant.now());
    }

    public boolean validarYActualizarActividad(String jti) {
        Instant ultimaActividad = sesionesActivas.get(jti);
        if (ultimaActividad == null) {
            return false;
        }
        Duration inactividad = Duration.between(ultimaActividad, Instant.now());
        if (inactividad.toMinutes() >= timeoutMinutes) {
            sesionesActivas.remove(jti);
            return false;
        }
        sesionesActivas.put(jti, Instant.now());
        return true;
    }

    public void revocarSesion(String jti) {
        if (jti != null) {
            sesionesActivas.remove(jti);
        }
    }
}
