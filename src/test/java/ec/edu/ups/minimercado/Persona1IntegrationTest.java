package ec.edu.ups.minimercado;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import ec.edu.ups.minimercado.dto.*;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

import java.math.BigDecimal;
import java.util.Map;

import static org.hamcrest.Matchers.*;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("h2")
class Persona1IntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    private String loginComoAdmin() throws Exception {
        LoginRequest req = new LoginRequest();
        req.setUsername("admin");
        req.setPassword("Admin2026");

        MvcResult result = mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(req)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[0].token", notNullValue()))
                .andExpect(jsonPath("$.data[0].expiraEnMinutos", is(15)))
                .andReturn();

        JsonNode root = objectMapper.readTree(result.getResponse().getContentAsString());
        return root.path("data").get(0).path("token").asText();
    }

    @Test
    void deberiaExponerDocumentacionSwaggerOpenApi() throws Exception {
        mockMvc.perform(get("/v3/api-docs"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.openapi", startsWith("3.")))
                .andExpect(jsonPath("$.info.title", containsString("Minimercado")));
    }

    @Test
    void flujoCompletoRolesUsuariosBloqueoAuditoriaYParametros() throws Exception {
        String tokenAdmin = loginComoAdmin();
        assertNotNull(tokenAdmin);

        // 1. Listar roles semilla (RF-01.01)
        mockMvc.perform(get("/api/roles")
                        .header("Authorization", "Bearer " + tokenAdmin))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data", hasSize(greaterThanOrEqualTo(3))));

        // 2. Crear nuevo rol con permisos granulares (RF-01.01)
        RolRequest nuevoRol = new RolRequest();
        nuevoRol.setNombre("Supervisor");
        nuevoRol.setPermisos(Map.of(
                "ventas", Map.of("lectura", true, "creacion", true, "modificacion", true, "anulacion", true)
        ));
        MvcResult rolRes = mockMvc.perform(post("/api/roles")
                        .header("Authorization", "Bearer " + tokenAdmin)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(nuevoRol)))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data[0].nombre", is("Supervisor")))
                .andReturn();
        int idRolSupervisor = objectMapper.readTree(rolRes.getResponse().getContentAsString())
                .path("data").get(0).path("idRol").asInt();

        // 3. Rechazar usuario con cédula inválida (RF-01.02)
        UsuarioRequest badCedula = new UsuarioRequest();
        badCedula.setIdRol(idRolSupervisor);
        badCedula.setCedula("1710034064");
        badCedula.setNombresCompletos("Prueba Invalida");
        badCedula.setUsername("invalido1");
        badCedula.setPassword("Clave2026");

        mockMvc.perform(post("/api/usuarios")
                        .header("Authorization", "Bearer " + tokenAdmin)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(badCedula)))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.errors[0].campo", is("cedula")));

        // 4. Registrar usuario válido con BCrypt (RF-01.02, RNF-02)
        UsuarioRequest nuevoUsuario = new UsuarioRequest();
        nuevoUsuario.setIdRol(idRolSupervisor);
        nuevoUsuario.setCedula("0926687856");
        nuevoUsuario.setNombresCompletos("Emily Mabel Ortega Constante");
        nuevoUsuario.setUsername("eortega");
        nuevoUsuario.setPassword("Cajero2026");

        MvcResult userRes = mockMvc.perform(post("/api/usuarios")
                        .header("Authorization", "Bearer " + tokenAdmin)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(nuevoUsuario)))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data[0].username", is("eortega")))
                .andExpect(jsonPath("$.data[0].passwordHash").doesNotExist())
                .andReturn();
        int idUsuario = objectMapper.readTree(userRes.getResponse().getContentAsString())
                .path("data").get(0).path("idUsuario").asInt();

        // 5. Bloqueo automático tras 3 intentos fallidos (RF-01.03, RNF-02)
        LoginRequest badLogin = new LoginRequest();
        badLogin.setUsername("eortega");
        badLogin.setPassword("ClaveMala1");

        for (int i = 1; i <= 3; i++) {
            mockMvc.perform(post("/api/auth/login")
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(objectMapper.writeValueAsString(badLogin)))
                    .andExpect(status().isUnauthorized());
        }

        // Incluso con la contraseña correcta, la cuenta debe seguir bloqueada
        LoginRequest goodLogin = new LoginRequest();
        goodLogin.setUsername("eortega");
        goodLogin.setPassword("Cajero2026");
        mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(goodLogin)))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.errors[0].campo", is("bloqueado")));

        // Desbloquear por Admin y verificar login exitoso
        mockMvc.perform(patch("/api/usuarios/" + idUsuario + "/desbloquear")
                        .header("Authorization", "Bearer " + tokenAdmin))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[0].bloqueado", is(false)));

        mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(goodLogin)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[0].token", notNullValue()));

        // 6. Parámetros generales: consultar, actualizar impuestos y generar secuencial (RF-01.09–01.12)
        ImpuestosRequest impReq = new ImpuestosRequest();
        impReq.setMoneda("USD");
        impReq.setDecimalesMoneda(2);
        impReq.setIvaTarifaGeneral(new BigDecimal("15.00"));
        impReq.setIvaTarifaCero(new BigDecimal("0.00"));

        mockMvc.perform(put("/api/configuracion/impuestos")
                        .header("Authorization", "Bearer " + tokenAdmin)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(impReq)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[0].ivaTarifaGeneral", is(15.00)));

        mockMvc.perform(post("/api/configuracion/secuenciales/VENTA/siguiente")
                        .header("Authorization", "Bearer " + tokenAdmin))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[0].secuencial", is("001-001-000000001")));

        // 7. Consultar bitácora de auditoría (RF-01.04) y verificar que registró los eventos
        mockMvc.perform(get("/api/auditoria")
                        .header("Authorization", "Bearer " + tokenAdmin))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data", hasSize(greaterThanOrEqualTo(5))));
    }
}
