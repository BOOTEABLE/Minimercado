package ec.edu.ups.minimercado.model;

import jakarta.persistence.*;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/**
 * Entidad ConfiguracionGeneral — Tabla 'configuracion_general' (RF-01.09 al RF-01.12).
 * Centraliza datos del establecimiento, impuestos/moneda, secuenciales/tickets y umbrales globales de inventario.
 */
@Entity
@Table(name = "configuracion_general")
public class ConfiguracionGeneral {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id_config")
    private Integer idConfig;

    // --- RF-01.09: Datos del establecimiento ---
    @Column(name = "razon_social", length = 150, nullable = false)
    private String razonSocial;

    @Column(name = "nombre_comercial", length = 150, nullable = false)
    private String nombreComercial;

    @Column(name = "ruc", length = 13, nullable = false)
    private String ruc;

    @Column(name = "direccion", length = 250, nullable = false)
    private String direccion;

    @Column(name = "telefono", length = 25, nullable = false)
    private String telefono;

    @Column(name = "logo_url", length = 300)
    private String logoUrl;

    // --- RF-01.10: Parametrización de impuestos y moneda ---
    @Column(name = "moneda", length = 10, nullable = false)
    private String moneda = "USD";

    @Column(name = "decimales_moneda", nullable = false)
    private Integer decimalesMoneda = 2;

    @Column(name = "iva_tarifa_general", precision = 5, scale = 2, nullable = false)
    private BigDecimal ivaTarifaGeneral = new BigDecimal("15.00");

    @Column(name = "iva_tarifa_cero", precision = 5, scale = 2, nullable = false)
    private BigDecimal ivaTarifaCero = new BigDecimal("0.00");

    // --- RF-01.11: Configuración de secuenciales y tickets ---
    @Column(name = "secuencial_venta", nullable = false)
    private Long secuencialVenta = 1L;

    @Column(name = "secuencial_orden_compra", nullable = false)
    private Long secuencialOrdenCompra = 1L;

    @Column(name = "secuencial_cierre_caja", nullable = false)
    private Long secuencialCierreCaja = 1L;

    @Column(name = "ticket_encabezado", length = 250)
    private String ticketEncabezado;

    @Column(name = "ticket_pie_pagina", length = 250)
    private String ticketPiePagina;

    // --- RF-01.12: Umbrales de alerta de inventario ---
    @Column(name = "umbral_stock_bajo_global", nullable = false)
    private Integer umbralStockBajoGlobal = 10;

    @Column(name = "dias_alerta_caducidad", nullable = false)
    private Integer diasAlertaCaducidad = 15;

    @Column(name = "actualizado_en", nullable = false)
    private LocalDateTime actualizadoEn = LocalDateTime.now();

    public ConfiguracionGeneral() {
    }

    public Integer getIdConfig() {
        return idConfig;
    }

    public void setIdConfig(Integer idConfig) {
        this.idConfig = idConfig;
    }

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

    public LocalDateTime getActualizadoEn() {
        return actualizadoEn;
    }

    public void setActualizadoEn(LocalDateTime actualizadoEn) {
        this.actualizadoEn = actualizadoEn;
    }
}
