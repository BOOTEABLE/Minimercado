package ec.edu.ups.minimercado.response;

import io.swagger.v3.oas.annotations.media.Schema;

/**
 * Clase estándar de error según la Figura 1 de la Tarea T02.03.
 */
@Schema(description = "Detalle estándar de un error de validación o negocio")
public class ErrorRest {

    @Schema(description = "Código HTTP o interno del error", example = "400")
    private int codigo;

    @Schema(description = "Mensaje descriptivo del error", example = "La cédula ingresada no es válida")
    private String mensaje;

    @Schema(description = "Campo asociado al error (si aplica)", example = "cedula")
    private String campo;

    public ErrorRest() {
    }

    public ErrorRest(int codigo, String mensaje, String campo) {
        this.codigo = codigo;
        this.mensaje = mensaje;
        this.campo = campo;
    }

    public int getCodigo() {
        return codigo;
    }

    public void setCodigo(int codigo) {
        this.codigo = codigo;
    }

    public String getMensaje() {
        return mensaje;
    }

    public void setMensaje(String mensaje) {
        this.mensaje = mensaje;
    }

    public String getCampo() {
        return campo;
    }

    public void setCampo(String campo) {
        this.campo = campo;
    }
}
