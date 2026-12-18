package ec.edu.ups.minimercado.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

@Schema(description = "Configuración de secuenciales y textos de ticket (RF-01.11)")
public class SecuencialesRequest {

    @NotNull
    @Min(value = 1, message = "El secuencial de ventas debe ser mayor o igual a 1")
    @Schema(example = "1")
    private Long secuencialVenta;

    @NotNull
    @Min(value = 1, message = "El secuencial de órdenes de compra debe ser mayor o igual a 1")
    @Schema(example = "1")
    private Long secuencialOrdenCompra;

    @NotNull
    @Min(value = 1, message = "El secuencial de cierres de caja debe ser mayor o igual a 1")
    @Schema(example = "1")
    private Long secuencialCierreCaja;

    @Size(max = 250)
    @Schema(example = "¡Gracias por preferirnos! Precios incluyen calidad garantizada.")
    private String ticketEncabezado;

    @Size(max = 250)
    @Schema(example = "Conserve su comprobante para reclamos o cambios en 48h.")
    private String ticketPiePagina;

    public Long getSecuencialVenta() {
        return secuencialVenta;
    }

    public void setSecuencialVenta(Long secuencialVenta) {
        this.secuencialVenta = secuencialVenta;
    }

    public Long getSecuencialOrdenCompra() {
        return secuencialOrdenCompra;
    }

    public void setSecuencialOrdenCompra(Long secuencialOrdenCompra) {
        this.secuencialOrdenCompra = secuencialOrdenCompra;
    }

    public Long getSecuencialCierreCaja() {
        return secuencialCierreCaja;
    }

    public void setSecuencialCierreCaja(Long secuencialCierreCaja) {
        this.secuencialCierreCaja = secuencialCierreCaja;
    }

    public String getTicketEncabezado() {
        return ticketEncabezado;
    }

    public void setTicketEncabezado(String ticketEncabezado) {
        this.ticketEncabezado = ticketEncabezado;
    }

    public String getTicketPiePagina() {
        return ticketPiePagina;
    }

    public void setTicketPiePagina(String ticketPiePagina) {
        this.ticketPiePagina = ticketPiePagina;
    }
}
