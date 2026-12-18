package ec.edu.ups.minimercado.service;

import ec.edu.ups.minimercado.dto.EstablecimientoRequest;
import ec.edu.ups.minimercado.dto.ImpuestosRequest;
import ec.edu.ups.minimercado.dto.SecuencialesRequest;
import ec.edu.ups.minimercado.dto.UmbralesRequest;
import ec.edu.ups.minimercado.exception.BusinessException;
import ec.edu.ups.minimercado.exception.ResourceNotFoundException;
import ec.edu.ups.minimercado.model.ConfiguracionGeneral;
import ec.edu.ups.minimercado.repository.ConfiguracionGeneralRepository;
import ec.edu.ups.minimercado.util.IdentificacionValidator;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;

/**
 * Servicio de Parámetros Generales del Minimercado (RF-01.09 al RF-01.12).
 * Registra automáticamente cada alteración de parámetros en la bitácora de auditoría (RF-01.04).
 */
@Service
public class ConfiguracionServiceImpl implements ConfiguracionService {

    private final ConfiguracionGeneralRepository configuracionRepository;
    private final AuditoriaService auditoriaService;

    public ConfiguracionServiceImpl(ConfiguracionGeneralRepository configuracionRepository,
                                    AuditoriaService auditoriaService) {
        this.configuracionRepository = configuracionRepository;
        this.auditoriaService = auditoriaService;
    }

    @Override
    @Transactional(readOnly = true)
    public ConfiguracionGeneral obtenerConfiguracion() {
        return configuracionRepository.findFirstByOrderByIdConfigAsc()
                .orElseThrow(() -> new ResourceNotFoundException(
                        "No existe una configuración general inicializada en el sistema", "configuracion"));
    }

    @Override
    @Transactional
    public ConfiguracionGeneral actualizarEstablecimiento(EstablecimientoRequest request, Integer idUsuarioActor) {
        String ruc = request.getRuc().trim();
        if (!IdentificacionValidator.esRucValido(ruc)) {
            throw new BusinessException("El RUC ecuatoriano de 13 dígitos no es válido", "ruc");
        }

        ConfiguracionGeneral config = obtenerConfiguracion();
        config.setRazonSocial(request.getRazonSocial().trim());
        config.setNombreComercial(request.getNombreComercial().trim());
        config.setRuc(ruc);
        config.setDireccion(request.getDireccion().trim());
        config.setTelefono(request.getTelefono().trim());
        config.setLogoUrl(request.getLogoUrl());
        config.setActualizadoEn(LocalDateTime.now());

        ConfiguracionGeneral guardada = configuracionRepository.save(config);
        auditoriaService.registrarEvento(idUsuarioActor, "CONFIGURACION",
                "ACTUALIZAR_ESTABLECIMIENTO",
                "Actualizados datos del establecimiento (RF-01.09): " + guardada.getNombreComercial()
                        + " — RUC " + guardada.getRuc());
        return guardada;
    }

    @Override
    @Transactional
    public ConfiguracionGeneral actualizarImpuestos(ImpuestosRequest request, Integer idUsuarioActor) {
        ConfiguracionGeneral config = obtenerConfiguracion();
        config.setMoneda(request.getMoneda().trim().toUpperCase());
        config.setDecimalesMoneda(request.getDecimalesMoneda());
        config.setIvaTarifaGeneral(request.getIvaTarifaGeneral());
        config.setIvaTarifaCero(request.getIvaTarifaCero());
        config.setActualizadoEn(LocalDateTime.now());

        ConfiguracionGeneral guardada = configuracionRepository.save(config);
        auditoriaService.registrarEvento(idUsuarioActor, "CONFIGURACION",
                "ACTUALIZAR_IMPUESTOS",
                "Actualizados impuestos/moneda (RF-01.10): " + guardada.getMoneda()
                        + ", IVA general=" + guardada.getIvaTarifaGeneral() + "%, IVA cero=" + guardada.getIvaTarifaCero() + "%");
        return guardada;
    }

    @Override
    @Transactional
    public ConfiguracionGeneral actualizarSecuenciales(SecuencialesRequest request, Integer idUsuarioActor) {
        ConfiguracionGeneral config = obtenerConfiguracion();
        config.setSecuencialVenta(request.getSecuencialVenta());
        config.setSecuencialOrdenCompra(request.getSecuencialOrdenCompra());
        config.setSecuencialCierreCaja(request.getSecuencialCierreCaja());
        config.setTicketEncabezado(request.getTicketEncabezado());
        config.setTicketPiePagina(request.getTicketPiePagina());
        config.setActualizadoEn(LocalDateTime.now());

        ConfiguracionGeneral guardada = configuracionRepository.save(config);
        auditoriaService.registrarEvento(idUsuarioActor, "CONFIGURACION",
                "ACTUALIZAR_SECUENCIALES",
                "Actualizados secuenciales y textos de ticket (RF-01.11): venta=" + guardada.getSecuencialVenta()
                        + ", ordenCompra=" + guardada.getSecuencialOrdenCompra()
                        + ", cierreCaja=" + guardada.getSecuencialCierreCaja());
        return guardada;
    }

    @Override
    @Transactional
    public ConfiguracionGeneral actualizarUmbrales(UmbralesRequest request, Integer idUsuarioActor) {
        ConfiguracionGeneral config = obtenerConfiguracion();
        config.setUmbralStockBajoGlobal(request.getUmbralStockBajoGlobal());
        config.setDiasAlertaCaducidad(request.getDiasAlertaCaducidad());
        config.setActualizadoEn(LocalDateTime.now());

        ConfiguracionGeneral guardada = configuracionRepository.save(config);
        auditoriaService.registrarEvento(idUsuarioActor, "CONFIGURACION",
                "ACTUALIZAR_UMBRALES",
                "Actualizados umbrales globales de inventario (RF-01.12): stockBajo="
                        + guardada.getUmbralStockBajoGlobal() + ", diasCaducidad=" + guardada.getDiasAlertaCaducidad());
        return guardada;
    }

    @Override
    @Transactional
    public String generarSiguienteSecuencial(String tipo) {
        ConfiguracionGeneral config = obtenerConfiguracion();
        String tipoNorm = tipo == null ? "" : tipo.trim().toUpperCase();
        String numeroFormateado;

        switch (tipoNorm) {
            case "VENTA" -> {
                long actual = config.getSecuencialVenta();
                config.setSecuencialVenta(actual + 1);
                numeroFormateado = String.format("001-001-%09d", actual);
            }
            case "ORDEN_COMPRA" -> {
                long actual = config.getSecuencialOrdenCompra();
                config.setSecuencialOrdenCompra(actual + 1);
                numeroFormateado = String.format("OC-%07d", actual);
            }
            case "CIERRE_CAJA" -> {
                long actual = config.getSecuencialCierreCaja();
                config.setSecuencialCierreCaja(actual + 1);
                numeroFormateado = String.format("CC-%07d", actual);
            }
            default -> throw new BusinessException(
                    "Tipo de secuencial no válido: '" + tipo + "'. Valores permitidos: VENTA, ORDEN_COMPRA, CIERRE_CAJA",
                    "tipo");
        }

        config.setActualizadoEn(LocalDateTime.now());
        configuracionRepository.save(config);
        return numeroFormateado;
    }
}
