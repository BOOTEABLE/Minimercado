package ec.edu.ups.minimercado.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;

@Schema(description = "Umbrales globales de alerta de inventario y caducidad (RF-01.12)")
public class UmbralesRequest {

    @NotNull(message = "El umbral global de stock bajo es obligatorio")
    @Min(value = 1, message = "El umbral de stock bajo debe ser al menos 1")
    @Schema(description = "Cantidad por defecto para alertas de stock bajo cuando un producto no tenga umbral individual", example = "10")
    private Integer umbralStockBajoGlobal;

    @NotNull(message = "Los días de antelación para alertas de caducidad son obligatorios")
    @Min(value = 1, message = "Los días de antelación deben ser al menos 1")
    @Schema(description = "Días de antelación para alertar sobre productos perecederos próximos a caducar", example = "15")
    private Integer diasAlertaCaducidad;

    public Integer getUmbralStockBajoGlobal() {
        return umbralStockBajoGlobal;
    }

    public void setUmbralStockBajoGlobal(Integer umbralStockBajoGlobal) {
        this.umbralStockBajoGlobal = umbralStockBajoGlobal;
    }

    public Integer getDiasAlertaCaducidad() {
        return diasAlertaCaducidad;
    }

    public void setDiasAlertaCaducidad(Integer diasAlertaCaducidad) {
        this.diasAlertaCaducidad = diasAlertaCaducidad;
    }
}
