package ec.edu.ups.minimercado.controller;

import ec.edu.ups.minimercado.config.SecurityUtils;
import ec.edu.ups.minimercado.dto.EstablecimientoRequest;
import ec.edu.ups.minimercado.dto.ImpuestosRequest;
import ec.edu.ups.minimercado.dto.SecuencialesRequest;
import ec.edu.ups.minimercado.dto.UmbralesRequest;
import ec.edu.ups.minimercado.model.ConfiguracionGeneral;
import ec.edu.ups.minimercado.response.ResponseRest;
import ec.edu.ups.minimercado.service.ConfiguracionService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/**
 * Controlador REST de Parámetros Generales del Minimercado (RF-01.09 al RF-01.12).
 */
@RestController
@RequestMapping("/api/configuracion")
@Tag(name = "5. Parámetros Generales (RF-01.09 al RF-01.12)",
        description = "Datos del establecimiento, IVA 15%/0% y moneda, secuenciales/tickets y umbrales globales de inventario")
public class ConfiguracionRestController {

    private final ConfiguracionService configuracionService;

    public ConfiguracionRestController(ConfiguracionService configuracionService) {
        this.configuracionService = configuracionService;
    }

    @GetMapping
    @Operation(summary = "Obtener configuración general vigente",
            description = "Devuelve los datos del establecimiento, impuestos, secuenciales y umbrales activos.")
    public ResponseEntity<ResponseRest<ConfiguracionGeneral>> obtener() {
        return ResponseEntity.ok(ResponseRest.ok(configuracionService.obtenerConfiguracion()));
    }

    @PutMapping("/establecimiento")
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Actualizar datos del establecimiento (RF-01.09)",
            description = "Actualiza razón social, nombre comercial, RUC (validado a 13 dígitos), dirección, teléfono y logo.")
    public ResponseEntity<ResponseRest<ConfiguracionGeneral>> actualizarEstablecimiento(
            @Valid @RequestBody EstablecimientoRequest request) {
        ConfiguracionGeneral actualizada = configuracionService
                .actualizarEstablecimiento(request, SecurityUtils.getCurrentUserId());
        return ResponseEntity.ok(ResponseRest.ok(actualizada));
    }

    @PutMapping("/impuestos")
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Actualizar impuestos y moneda (RF-01.10)",
            description = "Configura moneda oficial (USD, 2 decimales) y tarifas vigentes de IVA (15% y 0%).")
    public ResponseEntity<ResponseRest<ConfiguracionGeneral>> actualizarImpuestos(
            @Valid @RequestBody ImpuestosRequest request) {
        ConfiguracionGeneral actualizada = configuracionService
                .actualizarImpuestos(request, SecurityUtils.getCurrentUserId());
        return ResponseEntity.ok(ResponseRest.ok(actualizada));
    }

    @PutMapping("/secuenciales")
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Actualizar secuenciales y textos de ticket (RF-01.11)",
            description = "Configura números secuenciales iniciales para ventas, órdenes de compra, cierres de caja y textos de ticket.")
    public ResponseEntity<ResponseRest<ConfiguracionGeneral>> actualizarSecuenciales(
            @Valid @RequestBody SecuencialesRequest request) {
        ConfiguracionGeneral actualizada = configuracionService
                .actualizarSecuenciales(request, SecurityUtils.getCurrentUserId());
        return ResponseEntity.ok(ResponseRest.ok(actualizada));
    }

    @PostMapping("/secuenciales/{tipo}/siguiente")
    @Operation(summary = "Generar siguiente número secuencial (RF-01.11)",
            description = "Obtiene e incrementa atómicamente el siguiente secuencial para VENTA, ORDEN_COMPRA o CIERRE_CAJA.")
    public ResponseEntity<ResponseRest<Map<String, String>>> siguienteSecuencial(
            @Parameter(description = "Tipo de comprobante: VENTA, ORDEN_COMPRA o CIERRE_CAJA", example = "VENTA")
            @PathVariable String tipo) {
        String secuencial = configuracionService.generarSiguienteSecuencial(tipo);
        return ResponseEntity.ok(ResponseRest.ok(Map.of("tipo", tipo.toUpperCase(), "secuencial", secuencial)));
    }

    @PutMapping("/umbrales")
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Actualizar umbrales de alerta de inventario (RF-01.12)",
            description = "Define el umbral global por defecto de stock bajo y los días de antelación para alertas de caducidad.")
    public ResponseEntity<ResponseRest<ConfiguracionGeneral>> actualizarUmbrales(
            @Valid @RequestBody UmbralesRequest request) {
        ConfiguracionGeneral actualizada = configuracionService
                .actualizarUmbrales(request, SecurityUtils.getCurrentUserId());
        return ResponseEntity.ok(ResponseRest.ok(actualizada));
    }
}
