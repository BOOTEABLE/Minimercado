package ec.edu.ups.minimercado.response;

import io.swagger.v3.oas.annotations.media.Schema;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Clase estándar de respuesta REST genérica según la Figura 1 de la Tarea T02.03.
 *
 * @param <T> Tipo de recurso devuelto en la lista data.
 */
@Schema(description = "Envoltorio estándar de respuesta REST con lista de datos y lista de errores")
public class ResponseRest<T> {

    @Schema(description = "Lista de resultados devueltos por la operación")
    private List<T> data = new ArrayList<>();

    @Schema(description = "Lista de errores ocurridos durante la operación (vacía si fue exitosa)")
    private List<ErrorRest> errors = new ArrayList<>();

    public ResponseRest() {
    }

    public ResponseRest(List<T> data, List<ErrorRest> errors) {
        this.data = data != null ? data : new ArrayList<>();
        this.errors = errors != null ? errors : new ArrayList<>();
    }

    public static <T> ResponseRest<T> ok(List<T> data) {
        return new ResponseRest<>(data, new ArrayList<>());
    }

    public static <T> ResponseRest<T> ok(T item) {
        return new ResponseRest<>(item != null ? Collections.singletonList(item) : new ArrayList<>(), new ArrayList<>());
    }

    public static <T> ResponseRest<T> error(int codigo, String mensaje, String campo) {
        return new ResponseRest<>(new ArrayList<>(), Collections.singletonList(new ErrorRest(codigo, mensaje, campo)));
    }

    public static <T> ResponseRest<T> errors(List<ErrorRest> errors) {
        return new ResponseRest<>(new ArrayList<>(), errors);
    }

    public List<T> getData() {
        return data;
    }

    public void setData(List<T> data) {
        this.data = data;
    }

    public List<ErrorRest> getErrors() {
        return errors;
    }

    public void setErrors(List<ErrorRest> errors) {
        this.errors = errors;
    }
}
