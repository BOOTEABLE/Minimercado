package ec.edu.ups.minimercado.repository;

import ec.edu.ups.minimercado.model.ConfiguracionGeneral;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface ConfiguracionGeneralRepository extends JpaRepository<ConfiguracionGeneral, Integer> {
    Optional<ConfiguracionGeneral> findFirstByOrderByIdConfigAsc();
}
