package ec.edu.ups.minimercado.model;

import jakarta.persistence.*;

import java.time.LocalDateTime;

/**
 * Entidad AuditoriaLog — Tabla 'auditoria_logs' según ERD de SDD T02.02 (RF-01.04).
 * Bitácora inmutable de acciones críticas del sistema.
 */
@Entity
@Table(name = "auditoria_logs")
public class AuditoriaLog {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id_log")
    private Long idLog;

    @Column(name = "id_usuario")
    private Integer idUsuario;

    @Column(name = "modulo", length = 40, nullable = false)
    private String modulo;

    @Column(name = "accion", length = 120, nullable = false)
    private String accion;

    @Column(name = "detalle", columnDefinition = "TEXT")
    private String detalle;

    @Column(name = "fecha_hora", nullable = false)
    private LocalDateTime fechaHora;

    public AuditoriaLog() {
    }

    public AuditoriaLog(Integer idUsuario, String modulo, String accion, String detalle, LocalDateTime fechaHora) {
        this.idUsuario = idUsuario;
        this.modulo = modulo;
        this.accion = accion;
        this.detalle = detalle;
        this.fechaHora = fechaHora;
    }

    public Long getIdLog() {
        return idLog;
    }

    public void setIdLog(Long idLog) {
        this.idLog = idLog;
    }

    public Integer getIdUsuario() {
        return idUsuario;
    }

    public void setIdUsuario(Integer idUsuario) {
        this.idUsuario = idUsuario;
    }

    public String getModulo() {
        return modulo;
    }

    public void setModulo(String modulo) {
        this.modulo = modulo;
    }

    public String getAccion() {
        return accion;
    }

    public void setAccion(String accion) {
        this.accion = accion;
    }

    public String getDetalle() {
        return detalle;
    }

    public void setDetalle(String detalle) {
        this.detalle = detalle;
    }

    public LocalDateTime getFechaHora() {
        return fechaHora;
    }

    public void setFechaHora(LocalDateTime fechaHora) {
        this.fechaHora = fechaHora;
    }
}
