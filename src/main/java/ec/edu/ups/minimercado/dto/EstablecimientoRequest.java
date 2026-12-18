package ec.edu.ups.minimercado.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

@Schema(description = "Datos comerciales del establecimiento (RF-01.09)")
public class EstablecimientoRequest {

    @NotBlank(message = "La razón social es obligatoria")
    @Size(max = 150)
    @Schema(example = "MINIMERCADO LA ECONOMIA S.A.")
    private String razonSocial;

    @NotBlank(message = "El nombre comercial es obligatorio")
    @Size(max = 150)
    @Schema(example = "Minimercado La Economía")
    private String nombreComercial;

    @NotBlank(message = "El RUC es obligatorio")
    @Pattern(regexp = "\\d{13}", message = "El RUC debe tener exactamente 13 dígitos numéricos")
    @Schema(example = "1790016919001")
    private String ruc;

    @NotBlank(message = "La dirección física es obligatoria")
    @Size(max = 250)
    @Schema(example = "Av. 12 de Octubre y Patria, Quito - Ecuador")
    private String direccion;

    @NotBlank(message = "El teléfono de contacto es obligatorio")
    @Size(max = 25)
    @Schema(example = "02-2555123")
    private String telefono;

    @Size(max = 300)
    @Schema(example = "https://minimercado.ec/assets/logo.png")
    private String logoUrl;

    public String getRazonSocial() {
        return razonSocial;
    }

    public void setRazonSocial(String razonSocial) {
        this.razonSocial = razonSocial;
    }

    public String getNombreComercial() {
        return nombreComercial;
    }

    public void setNombreComercial(String nombreComercial) {
        this.nombreComercial = nombreComercial;
    }

    public String getRuc() {
        return ruc;
    }

    public void setRuc(String ruc) {
        this.ruc = ruc;
    }

    public String getDireccion() {
        return direccion;
    }

    public void setDireccion(String direccion) {
        this.direccion = direccion;
    }

    public String getTelefono() {
        return telefono;
    }

    public void setTelefono(String telefono) {
        this.telefono = telefono;
    }

    public String getLogoUrl() {
        return logoUrl;
    }

    public void setLogoUrl(String logoUrl) {
        this.logoUrl = logoUrl;
    }
}
