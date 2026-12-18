package ec.edu.ups.minimercado.exception;

public class BusinessException extends RuntimeException {
    private final String campo;

    public BusinessException(String message, String campo) {
        super(message);
        this.campo = campo;
    }

    public BusinessException(String message) {
        this(message, null);
    }

    public String getCampo() {
        return campo;
    }
}
