package ec.edu.ups.minimercado.config;

import ec.edu.ups.minimercado.exception.BusinessException;
import ec.edu.ups.minimercado.exception.ResourceNotFoundException;
import ec.edu.ups.minimercado.exception.UnauthorizedException;
import ec.edu.ups.minimercado.response.ErrorRest;
import ec.edu.ups.minimercado.response.ResponseRest;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.util.List;

/**
 * Manejador global de excepciones que garantiza respuestas consistentes usando ResponseRest y ErrorRest.
 */
@RestControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ResponseRest<Object>> handleValidation(MethodArgumentNotValidException ex) {
        List<ErrorRest> errors = ex.getBindingResult().getFieldErrors().stream()
                .map(fe -> new ErrorRest(HttpStatus.BAD_REQUEST.value(), fe.getDefaultMessage(), fe.getField()))
                .toList();
        return ResponseEntity.badRequest().body(ResponseRest.errors(errors));
    }

    @ExceptionHandler(BusinessException.class)
    public ResponseEntity<ResponseRest<Object>> handleBusiness(BusinessException ex) {
        return ResponseEntity.badRequest()
                .body(ResponseRest.error(HttpStatus.BAD_REQUEST.value(), ex.getMessage(), ex.getCampo()));
    }

    @ExceptionHandler(ResourceNotFoundException.class)
    public ResponseEntity<ResponseRest<Object>> handleNotFound(ResourceNotFoundException ex) {
        return ResponseEntity.status(HttpStatus.NOT_FOUND)
                .body(ResponseRest.error(HttpStatus.NOT_FOUND.value(), ex.getMessage(), ex.getCampo()));
    }

    @ExceptionHandler(UnauthorizedException.class)
    public ResponseEntity<ResponseRest<Object>> handleUnauthorized(UnauthorizedException ex) {
        return ResponseEntity.status(HttpStatus.UNAUTHORIZED)
                .body(ResponseRest.error(HttpStatus.UNAUTHORIZED.value(), ex.getMessage(), ex.getCampo()));
    }

    @ExceptionHandler(AccessDeniedException.class)
    public ResponseEntity<ResponseRest<Object>> handleAccessDenied(AccessDeniedException ex) {
        return ResponseEntity.status(HttpStatus.FORBIDDEN)
                .body(ResponseRest.error(HttpStatus.FORBIDDEN.value(),
                        "No tiene permisos suficientes para realizar esta operación", "autorizacion"));
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ResponseRest<Object>> handleGeneric(Exception ex) {
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(ResponseRest.error(HttpStatus.INTERNAL_SERVER_ERROR.value(),
                        "Error interno del servidor: " + ex.getMessage(), "servidor"));
    }
}
