package ec.edu.ups.minimercado.exception;

public class UnauthorizedException extends RuntimeException {
    private final String campo;

    public UnauthorizedException(String message, String campo) {
        super(message);
        this.campo = campo;
    }

    public UnauthorizedException(String message) {
        this(message, "credenciales");
    }

    public String getCampo() {
        return campo;
    }
}
