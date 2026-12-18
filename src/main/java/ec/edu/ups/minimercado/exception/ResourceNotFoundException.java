package ec.edu.ups.minimercado.exception;

public class ResourceNotFoundException extends RuntimeException {
    private final String campo;

    public ResourceNotFoundException(String message, String campo) {
        super(message);
        this.campo = campo;
    }

    public ResourceNotFoundException(String message) {
        this(message, "id");
    }

    public String getCampo() {
        return campo;
    }
}
