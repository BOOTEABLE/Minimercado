package ec.edu.ups.minimercado.config;

import ec.edu.ups.minimercado.model.ConfiguracionGeneral;
import ec.edu.ups.minimercado.model.Rol;
import ec.edu.ups.minimercado.model.Usuario;
import ec.edu.ups.minimercado.repository.ConfiguracionGeneralRepository;
import ec.edu.ups.minimercado.repository.RolRepository;
import ec.edu.ups.minimercado.repository.UsuarioRepository;
import org.springframework.boot.CommandLineRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Inicializador de datos semilla mínimos exigidos por RF-01.01, RF-01.02 y RF-01.09–01.12:
 * - 3 Roles base: Administrador, Cajero y Bodeguero con permisos granulares por módulo.
 * - Usuario administrador por defecto (admin / Admin2026) con contraseña encriptada con BCrypt.
 * - Configuración general inicial del minimercado (USD, IVA 15% y 0%, secuenciales en 1).
 */
@Component
public class DataInitializer implements CommandLineRunner {

    private final RolRepository rolRepository;
    private final UsuarioRepository usuarioRepository;
    private final ConfiguracionGeneralRepository configuracionRepository;
    private final PasswordEncoder passwordEncoder;

    public DataInitializer(RolRepository rolRepository,
                           UsuarioRepository usuarioRepository,
                           ConfiguracionGeneralRepository configuracionRepository,
                           PasswordEncoder passwordEncoder) {
        this.rolRepository = rolRepository;
        this.usuarioRepository = usuarioRepository;
        this.configuracionRepository = configuracionRepository;
        this.passwordEncoder = passwordEncoder;
    }

    @Override
    public void run(String... args) {
        Rol rolAdmin = crearRolSiNoExiste("Administrador", construirPermisosAdmin());
        crearRolSiNoExiste("Cajero", construirPermisosCajero());
        crearRolSiNoExiste("Bodeguero", construirPermisosBodeguero());

        if (!usuarioRepository.existsByUsernameIgnoreCase("admin")) {
            Usuario admin = new Usuario();
            admin.setRol(rolAdmin);
            admin.setCedula("1710034065");
            admin.setNombresCompletos("Administrador General Minimercado");
            admin.setUsername("admin");
            admin.setPasswordHash(passwordEncoder.encode("Admin2026"));
            admin.setIntentosFallidos(0);
            admin.setBloqueado(false);
            admin.setEstado(true);
            usuarioRepository.save(admin);
        }

        if (configuracionRepository.findFirstByOrderByIdConfigAsc().isEmpty()) {
            ConfiguracionGeneral config = new ConfiguracionGeneral();
            config.setRazonSocial("MINIMERCADO GRUPO 03 S.A.");
            config.setNombreComercial("Minimercado Grupo 03");
            config.setRuc("1790016919001");
            config.setDireccion("Av. 12 de Octubre y Patria, Quito - Ecuador");
            config.setTelefono("02-2555123");
            config.setLogoUrl("https://minimercado.ups.edu.ec/logo.png");
            config.setMoneda("USD");
            config.setDecimalesMoneda(2);
            config.setIvaTarifaGeneral(new BigDecimal("15.00"));
            config.setIvaTarifaCero(new BigDecimal("0.00"));
            config.setSecuencialVenta(1L);
            config.setSecuencialOrdenCompra(1L);
            config.setSecuencialCierreCaja(1L);
            config.setTicketEncabezado("Bienvenido a Minimercado Grupo 03 — Calidad y ahorro diario");
            config.setTicketPiePagina("Gracias por su compra. Conserve su ticket.");
            config.setUmbralStockBajoGlobal(10);
            config.setDiasAlertaCaducidad(15);
            config.setActualizadoEn(LocalDateTime.now());
            configuracionRepository.save(config);
        }
    }

    private Rol crearRolSiNoExiste(String nombre, Map<String, Map<String, Boolean>> permisos) {
        return rolRepository.findByNombreIgnoreCase(nombre)
                .orElseGet(() -> rolRepository.save(new Rol(nombre, permisos, true)));
    }

    private Map<String, Map<String, Boolean>> construirPermisosAdmin() {
        Map<String, Map<String, Boolean>> mapa = new LinkedHashMap<>();
        for (String mod : new String[]{"configuracion", "proveedores", "inventario", "ventas", "caja", "clientes", "reportes"}) {
            mapa.put(mod, permisos(true, true, true, true));
        }
        return mapa;
    }

    private Map<String, Map<String, Boolean>> construirPermisosCajero() {
        Map<String, Map<String, Boolean>> mapa = new LinkedHashMap<>();
        mapa.put("configuracion", permisos(false, false, false, false));
        mapa.put("proveedores", permisos(false, false, false, false));
        mapa.put("inventario", permisos(true, false, false, false));
        mapa.put("ventas", permisos(true, true, false, false));
        mapa.put("caja", permisos(true, true, true, false));
        mapa.put("clientes", permisos(true, true, true, false));
        mapa.put("reportes", permisos(true, false, false, false));
        return mapa;
    }

    private Map<String, Map<String, Boolean>> construirPermisosBodeguero() {
        Map<String, Map<String, Boolean>> mapa = new LinkedHashMap<>();
        mapa.put("configuracion", permisos(false, false, false, false));
        mapa.put("proveedores", permisos(true, false, false, false));
        mapa.put("inventario", permisos(true, true, true, false));
        mapa.put("ventas", permisos(false, false, false, false));
        mapa.put("caja", permisos(false, false, false, false));
        mapa.put("clientes", permisos(false, false, false, false));
        mapa.put("reportes", permisos(true, false, false, false));
        return mapa;
    }

    private Map<String, Boolean> permisos(boolean lectura, boolean creacion, boolean modificacion, boolean anulacion) {
        Map<String, Boolean> p = new LinkedHashMap<>();
        p.put("lectura", lectura);
        p.put("creacion", creacion);
        p.put("modificacion", modificacion);
        p.put("anulacion", anulacion);
        return p;
    }
}
