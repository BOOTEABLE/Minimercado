package ec.edu.ups.minimercado.service;

import ec.edu.ups.minimercado.model.AuditoriaLog;

import java.time.LocalDateTime;
import java.util.List;

public interface AuditoriaService {
    AuditoriaLog registrarEvento(Integer idUsuario, String modulo, String accion, String detalle);
    List<AuditoriaLog> consultarTodos();
    List<AuditoriaLog> consultarPorFiltros(Integer idUsuario, String modulo, LocalDateTime desde, LocalDateTime hasta);
}
