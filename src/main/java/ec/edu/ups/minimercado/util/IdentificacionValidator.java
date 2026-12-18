package ec.edu.ups.minimercado.util;

/**
 * Validador de documentos de identificación ecuatorianos (Cédula 10 dígitos y RUC 13 dígitos)
 * conforme a la normativa del Registro Civil y SRI del Ecuador (RF-01.02, RF-01.09, RF-02.01, RF-06.01).
 */
public final class IdentificacionValidator {

    private IdentificacionValidator() {
    }

    /**
     * Valida una cédula ecuatoriana de 10 dígitos usando el algoritmo oficial Módulo 10.
     */
    public static boolean esCedulaValida(String cedula) {
        if (cedula == null || !cedula.matches("\\d{10}")) {
            return false;
        }

        int provincia = Integer.parseInt(cedula.substring(0, 2));
        if ((provincia < 1 || provincia > 24) && provincia != 30) {
            return false;
        }

        int tercerDigito = Character.getNumericValue(cedula.charAt(2));
        if (tercerDigito < 0 || tercerDigito > 5) {
            return false;
        }

        int[] coeficientes = {2, 1, 2, 1, 2, 1, 2, 1, 2};
        int suma = 0;
        for (int i = 0; i < 9; i++) {
            int valor = Character.getNumericValue(cedula.charAt(i)) * coeficientes[i];
            if (valor >= 10) {
                valor -= 9;
            }
            suma += valor;
        }

        int digitoVerificador = Character.getNumericValue(cedula.charAt(9));
        int residuo = suma % 10;
        int esperado = (residuo == 0) ? 0 : (10 - residuo);

        return digitoVerificador == esperado;
    }

    /**
     * Valida un RUC ecuatoriano de 13 dígitos (persona natural, sociedad privada o entidad pública).
     */
    public static boolean esRucValido(String ruc) {
        if (ruc == null || !ruc.matches("\\d{13}")) {
            return false;
        }

        int provincia = Integer.parseInt(ruc.substring(0, 2));
        if ((provincia < 1 || provincia > 24) && provincia != 30) {
            return false;
        }

        int tercerDigito = Character.getNumericValue(ruc.charAt(2));

        // Persona natural: los primeros 10 dígitos son una cédula válida y termina en 001..999 (no 000)
        if (tercerDigito >= 0 && tercerDigito <= 5) {
            return !ruc.endsWith("000") && esCedulaValida(ruc.substring(0, 10));
        }

        // Entidad pública (tercer dígito = 6): módulo 11, establecimiento 0001..9999
        if (tercerDigito == 6) {
            if (ruc.endsWith("0000")) {
                return false;
            }
            int[] coef = {3, 2, 7, 6, 5, 4, 3, 2};
            return validarModulo11(ruc, coef, 8);
        }

        // Sociedad privada / extranjera (tercer dígito = 9): módulo 11, establecimiento 001..999
        if (tercerDigito == 9) {
            if (ruc.endsWith("000")) {
                return false;
            }
            int[] coef = {4, 3, 2, 7, 6, 5, 4, 3, 2};
            return validarModulo11(ruc, coef, 9);
        }

        return false;
    }

    private static boolean validarModulo11(String ruc, int[] coeficientes, int posVerificador) {
        int suma = 0;
        for (int i = 0; i < coeficientes.length; i++) {
            suma += Character.getNumericValue(ruc.charAt(i)) * coeficientes[i];
        }
        int residuo = suma % 11;
        int esperado = (residuo == 0) ? 0 : (11 - residuo);
        if (esperado == 10) {
            return false;
        }
        int digitoVerificador = Character.getNumericValue(ruc.charAt(posVerificador));
        return digitoVerificador == esperado;
    }
}
