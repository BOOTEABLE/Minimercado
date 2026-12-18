package ec.edu.ups.minimercado.controller;

import ec.edu.ups.minimercado.config.SecurityUtils;
import ec.edu.ups.minimercado.dto.AuditoriaRequest;
import ec.edu.ups.minimercado.model.AuditoriaLog;
import ec.edu.ups.minimercado.response.ResponseRest;
import ec.edu.ups.minimercado.service.AuditoriaService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDateTime;
import java.util.List;

/**
 * Controlador REST de la Bitácora de Auditoría inmutable (RF-01.04).
 * No expone PUT ni DELETE para garantizar la inmutabilidad de los registros.
 */
@RestController
@RequestMapping("/api/auditoria")
@Tag(name = "4. Bitácora de Auditoría (RF-01.04)",
        description = "Registro y consulta inmutable de acciones críticas (modificación de perfiles, anulaciones, parámetros)")
public class AuditoriaRestController {

    private final AuditoriaService auditoriaService;

    public AuditoriaRestController(AuditoriaService auditoriaService) {
        this.auditoriaService = auditoriaService;
    }

    @GetMapping
    @PreAuthorize("hasRole('ADMINISTRADOR')")
    @Operation(summary = "Consultar bitácora de auditoría",
            description = "Consulta eventos registrados filtrables por usuario, módulo y rango de fechas (ordenados del más reciente al más antiguo).")
    public ResponseEntity<ResponseRest<AuditoriaLog>> consultar(
            @Parameter(description = "ID del usuario que ejecutó la acción")
            @RequestParam(required = false) Integer idUsuario,
            @Parameter(description = "Módulo (ej. CONFIGURACION, SEGURIDAD, VENTAS, INVENTARIO)")
            @RequestParam(required = false) String modulo,
            @Parameter(description = "Fecha/hora inicial ISO (ej. 2026-12-01T00:00:00)")
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime desde,
            @Parameter(description = "Fecha/hora final ISO (ej. 2026-12-31T23:59:59)")
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime hasta) {
        List<AuditoriaLog> logs = auditoriaService.consultarPorFiltros(idUsuario, modulo, desde, hasta);
        return ResponseEntity.ok(ResponseRest.ok(logs));
    }

    @PostMapping
    @Operation(summary = "Registrar evento crítico en auditoría",
            description = "Permite a los módulos del sistema registrar una acción crítica vinculada automáticamente al usuario autenticado.")
    public ResponseEntity<ResponseRest<AuditoriaLog>> registrar(@Valid @RequestBody AuditoriaRequest request) {
        AuditoriaLog log = auditoriaService.registrarEvento(
                SecurityUtils.getCurrentUserId(),
                request.getModulo(),
                request.getAccion(),
                request.getDetalle()
        );
        return ResponseEntity.status(HttpStatus.CREATED).body(ResponseRest.ok(log));
    }
}
