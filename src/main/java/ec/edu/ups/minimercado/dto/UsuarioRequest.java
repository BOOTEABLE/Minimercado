package ec.edu.ups.minimercado.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

@Schema(description = "Solicitud de registro de un nuevo usuario (RF-01.02)")
public class UsuarioRequest {

    @NotNull(message = "El ID de rol es obligatorio")
    @Schema(description = "Identificador del perfil/rol asignado", example = "2")
    private Integer idRol;

    @NotBlank(message = "La cédula es obligatoria")
    @Pattern(regexp = "\\d{10}", message = "La cédula debe tener exactamente 10 dígitos numéricos")
    @Schema(description = "Número de cédula ecuatoriana válida de 10 dígitos", example = "1710034065")
    private String cedula;

    @NotBlank(message = "Los nombres completos son obligatorios")
    @Size(max = 120, message = "Los nombres completos no pueden superar los 120 caracteres")
    @Schema(description = "Nombres y apellidos completos del usuario", example = "Emily Mabel Ortega Constante")
    private String nombresCompletos;

    @NotBlank(message = "El nombre de usuario es obligatorio")
    @Size(min = 4, max = 40, message = "El nombre de usuario debe tener entre 4 y 40 caracteres")
    @Schema(description = "Nombre de usuario único para iniciar sesión", example = "eortega")
    private String username;

    @NotBlank(message = "La contraseña es obligatoria")
    @Pattern(
            regexp = "^(?=.*[A-Za-z])(?=.*\\d).{8,}$",
            message = "La contraseña debe tener mínimo 8 caracteres alfanuméricos (al menos una letra y un número)"
    )
    @Schema(description = "Contraseña en texto plano (se encripta con BCrypt antes de guardar)", example = "Cajero2026")
    private String password;

    @Schema(description = "Estado inicial de la cuenta (true = Activo, false = Inactivo)", example = "true")
    private Boolean estado = true;

    public Integer getIdRol() {
        return idRol;
    }

    public void setIdRol(Integer idRol) {
        this.idRol = idRol;
    }

    public String getCedula() {
        return cedula;
    }

    public void setCedula(String cedula) {
        this.cedula = cedula;
    }

    public String getNombresCompletos() {
        return nombresCompletos;
    }

    public void setNombresCompletos(String nombresCompletos) {
        this.nombresCompletos = nombresCompletos;
    }

    public String getUsername() {
        return username;
    }

    public void setUsername(String username) {
        this.username = username;
    }

    public String getPassword() {
        return password;
    }

    public void setPassword(String password) {
        this.password = password;
    }

    public Boolean getEstado() {
        return estado;
    }

    public void setEstado(Boolean estado) {
        this.estado = estado;
    }
}
