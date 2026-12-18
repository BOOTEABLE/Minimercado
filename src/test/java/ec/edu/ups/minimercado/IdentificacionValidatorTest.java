package ec.edu.ups.minimercado;

import ec.edu.ups.minimercado.util.IdentificacionValidator;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class IdentificacionValidatorTest {

    @Test
    void deberiaValidarCedulaEcuatorianaCorrecta() {
        assertTrue(IdentificacionValidator.esCedulaValida("1710034065"));
        assertTrue(IdentificacionValidator.esCedulaValida("0926687856"));
    }

    @Test
    void deberiaRechazarCedulaInvalida() {
        assertFalse(IdentificacionValidator.esCedulaValida("1710034064")); // dígito verificador incorrecto
        assertFalse(IdentificacionValidator.esCedulaValida("9910034065")); // provincia inválida
        assertFalse(IdentificacionValidator.esCedulaValida("12345"));      // longitud inválida
        assertFalse(IdentificacionValidator.esCedulaValida("abcdefghij")); // no numérica
        assertFalse(IdentificacionValidator.esCedulaValida(null));
    }

    @Test
    void deberiaValidarRucEcuatoriano() {
        assertTrue(IdentificacionValidator.esRucValido("1790016919001")); // sociedad privada
        assertTrue(IdentificacionValidator.esRucValido("1710034065001")); // persona natural
        assertFalse(IdentificacionValidator.esRucValido("1710034065000")); // establecimiento 000 inválido
        assertFalse(IdentificacionValidator.esRucValido("179001691999"));  // 12 dígitos
    }
}
