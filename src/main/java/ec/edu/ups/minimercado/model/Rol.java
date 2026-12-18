package ec.edu.ups.minimercado.model;

import jakarta.persistence.*;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.util.HashMap;
import java.util.Map;

/**
 * Entidad Rol — Tabla 'roles' según ERD de SDD T02.02 (RF-01.01).
 * Almacena permisos granulares (lectura, creacion, modificacion, anulacion) por módulo funcional.
 */
@Entity
@Table(name = "roles")
public class Rol {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id_rol")
    private Integer idRol;

    @Column(name = "nombre", length = 40, nullable = false, unique = true)
    private String nombre;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "permisos_json", nullable = false)
    private Map<String, Map<String, Boolean>> permisos = new HashMap<>();

    @Column(name = "activo", nullable = false)
    private Boolean activo = true;

    public Rol() {
    }

    public Rol(String nombre, Map<String, Map<String, Boolean>> permisos, Boolean activo) {
        this.nombre = nombre;
        this.permisos = permisos != null ? permisos : new HashMap<>();
        this.activo = activo != null ? activo : true;
    }

    /**
     * Asigna un permiso granular a un módulo específico (Diagrama de Clases UML).
     */
    public void asignarPermiso(String modulo, String accion, boolean permitido) {
        this.permisos
                .computeIfAbsent(modulo, k -> new HashMap<>())
                .put(accion, permitido);
    }

    /**
     * Valida si el rol tiene acceso a una acción dentro de un módulo (Diagrama de Clases UML).
     */
    public boolean validarAcceso(String modulo, String accion) {
        if (Boolean.FALSE.equals(this.activo) || this.permisos == null) {
            return false;
        }
        Map<String, Boolean> permisosModulo = this.permisos.get(modulo);
        return permisosModulo != null && Boolean.TRUE.equals(permisosModulo.get(accion));
    }

    public Integer getIdRol() {
        return idRol;
    }

    public void setIdRol(Integer idRol) {
        this.idRol = idRol;
    }

    public String getNombre() {
        return nombre;
    }

    public void setNombre(String nombre) {
        this.nombre = nombre;
    }

    public Map<String, Map<String, Boolean>> getPermisos() {
        return permisos;
    }

    public void setPermisos(Map<String, Map<String, Boolean>> permisos) {
        this.permisos = permisos != null ? permisos : new HashMap<>();
    }

    public Boolean getActivo() {
        return activo;
    }

    public void setActivo(Boolean activo) {
        this.activo = activo;
    }
}
