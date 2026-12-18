package ec.edu.ups.minimercado.service;

import ec.edu.ups.minimercado.model.AuditoriaLog;
import ec.edu.ups.minimercado.repository.AuditoriaLogRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

/**
 * Servicio inmutable de Bitácora de Auditoría (RF-01.04, DA-03).
 * Solo permite registrar y consultar eventos (sin modificación ni eliminación).
 */
@Service
public class AuditoriaServiceImpl implements AuditoriaService {

    private final AuditoriaLogRepository auditoriaLogRepository;

    public AuditoriaServiceImpl(AuditoriaLogRepository auditoriaLogRepository) {
        this.auditoriaLogRepository = auditoriaLogRepository;
    }

    @Override
    @Transactional
    public AuditoriaLog registrarEvento(Integer idUsuario, String modulo, String accion, String detalle) {
        AuditoriaLog log = new AuditoriaLog(
                idUsuario,
                modulo != null ? modulo.trim().toUpperCase() : "GENERAL",
                accion != null ? accion.trim().toUpperCase() : "EVENTO",
                detalle,
                LocalDateTime.now()
        );
        return auditoriaLogRepository.save(log);
    }

    @Override
    @Transactional(readOnly = true)
    public List<AuditoriaLog> consultarTodos() {
        return auditoriaLogRepository.findAllByOrderByFechaHoraDesc();
    }

    @Override
    @Transactional(readOnly = true)
    public List<AuditoriaLog> consultarPorFiltros(Integer idUsuario, String modulo, LocalDateTime desde, LocalDateTime hasta) {
        String moduloFiltro = (modulo != null && !modulo.isBlank()) ? modulo.trim() : null;
        return auditoriaLogRepository.buscarPorFiltros(idUsuario, moduloFiltro, desde, hasta);
    }
}
