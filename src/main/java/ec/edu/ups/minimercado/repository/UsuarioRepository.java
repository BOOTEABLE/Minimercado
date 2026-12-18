package ec.edu.ups.minimercado.repository;

import ec.edu.ups.minimercado.model.Usuario;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public interface UsuarioRepository extends JpaRepository<Usuario, Integer> {
    Optional<Usuario> findByUsernameIgnoreCase(String username);
    Optional<Usuario> findByCedula(String cedula);
    boolean existsByCedula(String cedula);
    boolean existsByUsernameIgnoreCase(String username);
    List<Usuario> findByEstadoTrue();
}
