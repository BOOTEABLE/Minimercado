package ec.edu.ups.minimercado.service;

import ec.edu.ups.minimercado.dto.LoginRequest;
import ec.edu.ups.minimercado.dto.LoginResponse;
import ec.edu.ups.minimercado.dto.UsuarioResponse;

public interface AuthService {
    LoginResponse login(LoginRequest request);
    UsuarioResponse obtenerPerfilActual(String username);
    void logout(String authorizationHeader, Integer idUsuario);
}
