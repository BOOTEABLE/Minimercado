package ec.edu.ups.minimercado.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import java.util.Map;

@Schema(description = "Datos para crear o actualizar un rol con permisos granulares por módulo (RF-01.01)")
public class RolRequest {

    @NotBlank(message = "El nombre del rol es obligatorio")
    @Size(max = 40, message = "El nombre del rol no puede superar los 40 caracteres")
    @Schema(description = "Nombre único del perfil", example = "Supervisor")
    private String nombre;

    @NotNull(message = "El mapa de permisos por módulo es obligatorio")
    @Schema(description = "Permisos granulares por módulo (lectura, creacion, modificacion, anulacion)",
            example = "{\"ventas\":{\"lectura\":true,\"creacion\":true,\"modificacion\":false,\"anulacion\":true}}")
    private Map<String, Map<String, Boolean>> permisos;

    @Schema(description = "Estado del rol (true = Activo, false = Inactivo)", example = "true")
    private Boolean activo = true;

    public String getNombre() {
        return nombre;
    }

    public void setNombre(String nombre) {
        this.nombre = nombre;
    }

    public Map<String, Map<String, Boolean>> getPermisos() {
        return permisos;
    }

    public void setPermisos(Map<String, Map<String, Boolean>> permisos) {
        this.permisos = permisos;
    }

    public Boolean getActivo() {
        return activo;
    }

    public void setActivo(Boolean activo) {
        this.activo = activo;
    }
}
