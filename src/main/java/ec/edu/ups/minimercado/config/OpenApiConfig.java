package ec.edu.ups.minimercado.config;

import io.swagger.v3.oas.models.Components;
import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Contact;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.security.SecurityRequirement;
import io.swagger.v3.oas.models.security.SecurityScheme;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * Configuración de Swagger / OpenAPI 3 para la documentación de todos los servicios REST.
 */
@Configuration
public class OpenApiConfig {

    private static final String SECURITY_SCHEME_NAME = "bearerAuth";

    @Bean
    public OpenAPI minimercadoOpenAPI() {
        return new OpenAPI()
                .info(new Info()
                        .title("API REST — Sistema de Gestión de Minimercado (Grupo 03)")
                        .version("1.0.0")
                        .description("Backend en arquitectura por capas (Modelo -> Repositorio -> Servicio -> Controlador) "
                                + "construido según SRS T02.01 y SDD T02.02. Universidad Politécnica Salesiana — Ecuador.")
                        .contact(new Contact()
                                .name("Grupo 03 — Ingeniería de Software (UPS)")
                                .email("emybel2005@gmail.com")))
                .addSecurityItem(new SecurityRequirement().addList(SECURITY_SCHEME_NAME))
                .components(new Components()
                        .addSecuritySchemes(SECURITY_SCHEME_NAME, new SecurityScheme()
                                .name(SECURITY_SCHEME_NAME)
                                .type(SecurityScheme.Type.HTTP)
                                .scheme("bearer")
                                .bearerFormat("JWT")
                                .description("Ingrese el token JWT obtenido en POST /api/auth/login")));
    }
}
