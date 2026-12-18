package ec.edu.ups.minimercado.service;

import ec.edu.ups.minimercado.dto.EstablecimientoRequest;
import ec.edu.ups.minimercado.dto.ImpuestosRequest;
import ec.edu.ups.minimercado.dto.SecuencialesRequest;
import ec.edu.ups.minimercado.dto.UmbralesRequest;
import ec.edu.ups.minimercado.model.ConfiguracionGeneral;

public interface ConfiguracionService {
    ConfiguracionGeneral obtenerConfiguracion();
    ConfiguracionGeneral actualizarEstablecimiento(EstablecimientoRequest request, Integer idUsuarioActor);
    ConfiguracionGeneral actualizarImpuestos(ImpuestosRequest request, Integer idUsuarioActor);
    ConfiguracionGeneral actualizarSecuenciales(SecuencialesRequest request, Integer idUsuarioActor);
    ConfiguracionGeneral actualizarUmbrales(UmbralesRequest request, Integer idUsuarioActor);
    String generarSiguienteSecuencial(String tipo);
}
