package ec.edu.ups.minimercado.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

@Schema(description = "Solicitud para registrar un evento crítico en la bitácora de auditoría (RF-01.04)")
public class AuditoriaRequest {

    @NotBlank(message = "El módulo es obligatorio")
    @Size(max = 40, message = "El módulo no puede superar los 40 caracteres")
    @Schema(description = "Nombre del módulo que origina el evento", example = "VENTAS")
    private String modulo;

    @NotBlank(message = "La acción es obligatoria")
    @Size(max = 120, message = "La acción no puede superar los 120 caracteres")
    @Schema(description = "Acción crítica ejecutada", example = "ANULAR_VENTA")
    private String accion;

    @Schema(description = "Descripción detallada del evento", example = "Anulación de ticket #000012 autorizada por admin")
    private String detalle;

    public String getModulo() {
        return modulo;
    }

    public void setModulo(String modulo) {
        this.modulo = modulo;
    }

    public String getAccion() {
        return accion;
    }

    public void setAccion(String accion) {
        this.accion = accion;
    }

    public String getDetalle() {
        return detalle;
    }

    public void setDetalle(String detalle) {
        this.detalle = detalle;
    }
}
