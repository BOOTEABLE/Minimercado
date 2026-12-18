package ec.edu.ups.minimercado.repository;

import ec.edu.ups.minimercado.model.AuditoriaLog;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.time.LocalDateTime;
import java.util.List;

@Repository
public interface AuditoriaLogRepository extends JpaRepository<AuditoriaLog, Long> {

    List<AuditoriaLog> findAllByOrderByFechaHoraDesc();

    @Query("SELECT a FROM AuditoriaLog a WHERE "
            + "(:idUsuario IS NULL OR a.idUsuario = :idUsuario) AND "
            + "(:modulo IS NULL OR LOWER(a.modulo) = LOWER(:modulo)) AND "
            + "(:desde IS NULL OR a.fechaHora >= :desde) AND "
            + "(:hasta IS NULL OR a.fechaHora <= :hasta) "
            + "ORDER BY a.fechaHora DESC")
    List<AuditoriaLog> buscarPorFiltros(
            @Param("idUsuario") Integer idUsuario,
            @Param("modulo") String modulo,
            @Param("desde") LocalDateTime desde,
            @Param("hasta") LocalDateTime hasta);
}
