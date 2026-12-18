package ec.edu.ups.minimercado.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.*;

import java.math.BigDecimal;

@Schema(description = "Parametrización de impuestos y moneda oficial (RF-01.10)")
public class ImpuestosRequest {

    @NotBlank(message = "La moneda oficial es obligatoria")
    @Size(max = 10)
    @Schema(example = "USD")
    private String moneda = "USD";

    @NotNull(message = "La precisión de decimales es obligatoria")
    @Min(0)
    @Max(4)
    @Schema(example = "2")
    private Integer decimalesMoneda = 2;

    @NotNull(message = "La tarifa general de IVA es obligatoria")
    @DecimalMin("0.00")
    @DecimalMax("100.00")
    @Schema(description = "Tarifa vigente de IVA gravado en porcentaje", example = "15.00")
    private BigDecimal ivaTarifaGeneral = new BigDecimal("15.00");

    @NotNull(message = "La tarifa cero de IVA es obligatoria")
    @DecimalMin("0.00")
    @DecimalMax("100.00")
    @Schema(description = "Tarifa de IVA 0% en porcentaje", example = "0.00")
    private BigDecimal ivaTarifaCero = new BigDecimal("0.00");

    public String getMoneda() {
        return moneda;
    }

    public void setMoneda(String moneda) {
        this.moneda = moneda;
    }

    public Integer getDecimalesMoneda() {
        return decimalesMoneda;
    }

    public void setDecimalesMoneda(Integer decimalesMoneda) {
        this.decimalesMoneda = decimalesMoneda;
    }

    public BigDecimal getIvaTarifaGeneral() {
        return ivaTarifaGeneral;
    }

    public void setIvaTarifaGeneral(BigDecimal ivaTarifaGeneral) {
        this.ivaTarifaGeneral = ivaTarifaGeneral;
    }

    public BigDecimal getIvaTarifaCero() {
        return ivaTarifaCero;
    }

    public void setIvaTarifaCero(BigDecimal ivaTarifaCero) {
        this.ivaTarifaCero = ivaTarifaCero;
    }
}
