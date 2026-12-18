package ec.edu.ups.minimercado.dto;

import ec.edu.ups.minimercado.model.Usuario;
import io.swagger.v3.oas.annotations.media.Schema;

import java.util.Map;

@Schema(description = "Vista pública del usuario (sin exponer password_hash)")
public class UsuarioResponse {

    private Integer idUsuario;
    private String cedula;
    private String nombresCompletos;
    private String username;
    private Integer idRol;
    private String nombreRol;
    private Map<String, Map<String, Boolean>> permisos;
    private Integer intentosFallidos;
    private Boolean bloqueado;
    private Boolean estado;

    public static UsuarioResponse fromEntity(Usuario u) {
        UsuarioResponse dto = new UsuarioResponse();
        dto.setIdUsuario(u.getIdUsuario());
        dto.setCedula(u.getCedula());
        dto.setNombresCompletos(u.getNombresCompletos());
        dto.setUsername(u.getUsername());
        if (u.getRol() != null) {
            dto.setIdRol(u.getRol().getIdRol());
            dto.setNombreRol(u.getRol().getNombre());
            dto.setPermisos(u.getRol().getPermisos());
        }
        dto.setIntentosFallidos(u.getIntentosFallidos());
        dto.setBloqueado(u.getBloqueado());
        dto.setEstado(u.getEstado());
        return dto;
    }

    public Integer getIdUsuario() {
        return idUsuario;
    }

    public void setIdUsuario(Integer idUsuario) {
        this.idUsuario = idUsuario;
    }

    public String getCedula() {
        return cedula;
    }

    public void setCedula(String cedula) {
        this.cedula = cedula;
    }

    public String getNombresCompletos() {
        return nombresCompletos;
    }

    public void setNombresCompletos(String nombresCompletos) {
        this.nombresCompletos = nombresCompletos;
    }

    public String getUsername() {
        return username;
    }

    public void setUsername(String username) {
        this.username = username;
    }

    public Integer getIdRol() {
        return idRol;
    }

    public void setIdRol(Integer idRol) {
        this.idRol = idRol;
    }

    public String getNombreRol() {
        return nombreRol;
    }

    public void setNombreRol(String nombreRol) {
        this.nombreRol = nombreRol;
    }

    public Map<String, Map<String, Boolean>> getPermisos() {
        return permisos;
    }

    public void setPermisos(Map<String, Map<String, Boolean>> permisos) {
        this.permisos = permisos;
    }

    public Integer getIntentosFallidos() {
        return intentosFallidos;
    }

    public void setIntentosFallidos(Integer intentosFallidos) {
        this.intentosFallidos = intentosFallidos;
    }

    public Boolean getBloqueado() {
        return bloqueado;
    }

    public void setBloqueado(Boolean bloqueado) {
        this.bloqueado = bloqueado;
    }

    public Boolean getEstado() {
        return estado;
    }

    public void setEstado(Boolean estado) {
        this.estado = estado;
    }
}
