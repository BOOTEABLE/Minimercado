package ec.edu.ups.minimercado.dto;

import io.swagger.v3.oas.annotations.media.Schema;

import java.time.LocalDateTime;

@Schema(description = "Respuesta de autenticación exitosa con token JWT (expira en 15 minutos)")
public class LoginResponse {

    @Schema(description = "Token JWT tipo Bearer")
    private String token;

    @Schema(description = "Tipo de token", example = "Bearer")
    private String tipo = "Bearer";

    @Schema(description = "Tiempo de expiración en minutos", example = "15")
    private long expiraEnMinutos;

    @Schema(description = "Fecha y hora exacta de expiración de la sesión")
    private LocalDateTime expiraEn;

    @Schema(description = "Datos y permisos del usuario autenticado")
    private UsuarioResponse usuario;

    public LoginResponse() {
    }

    public LoginResponse(String token, long expiraEnMinutos, LocalDateTime expiraEn, UsuarioResponse usuario) {
        this.token = token;
        this.expiraEnMinutos = expiraEnMinutos;
        this.expiraEn = expiraEn;
        this.usuario = usuario;
    }

    public String getToken() {
        return token;
    }

    public void setToken(String token) {
        this.token = token;
    }

    public String getTipo() {
        return tipo;
    }

    public void setTipo(String tipo) {
        this.tipo = tipo;
    }

    public long getExpiraEnMinutos() {
        return expiraEnMinutos;
    }

    public void setExpiraEnMinutos(long expiraEnMinutos) {
        this.expiraEnMinutos = expiraEnMinutos;
    }

    public LocalDateTime getExpiraEn() {
        return expiraEn;
    }

    public void setExpiraEn(LocalDateTime expiraEn) {
        this.expiraEn = expiraEn;
    }

    public UsuarioResponse getUsuario() {
        return usuario;
    }

    public void setUsuario(UsuarioResponse usuario) {
        this.usuario = usuario;
    }
}
