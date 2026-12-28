
package com.example.leafdoc.config;

import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.info.Contact;
import io.swagger.v3.oas.models.servers.Server;
import io.swagger.v3.oas.models.tags.Tag;
import io.swagger.v3.oas.models.Components;
import io.swagger.v3.oas.models.security.SecurityScheme;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class SwaggerConfig {

    @Bean
    public OpenAPI leafDocOpenAPI() {

        return new OpenAPI()

                // API Information
                .info(new Info()
                        .title("LeafDoc Backend API")
                        .description("""
                    REST API for LeafDoc - Plant Disease Detection Platform.

                    Features:
                    - User registration and authentication
                    - Email verification and password management
                    - JWT-based session management
                    - Plant creation and management
                    - Plant image upload and history
                    - Machine learning disease prediction
                    - Automated plant disease scanning
                    - Scan history and management

                    Authentication:
                    Protected endpoints require a valid JWT
                    stored in the accessToken HTTP cookie.

                    CSRF protection:
                    All state-changing requests (POST, PUT, PATCH, DELETE)
                    require the X-XSRF-TOKEN header. Call GET /auth/csrf first
                    to obtain the token and the XSRF-TOKEN cookie.

                    Image Requirements:
                    - Supported formats: JPEG, PNG, WebP
                    - Maximum file size: 2 MB

                    ML Service:
                    - Image prediction returns a concise DiagnosisCard with
                      plain-language guidance from disease catalog 5.0.0-clean
                    - ML service health check

                    All plant, image and scan resources
                    are scoped to the authenticated user.
                    """)
                        .version("1.0.0")
                        .contact(new Contact()
                                .name("LeafDoc Development Team")
                        )
                )

                // Local Server
                .servers(java.util.List.of(
                        new Server()
                                .url("http://localhost:8080/api")
                                .description("Local Development Server")
                ))

                // JWT Cookie Authentication
                .components(new Components()
                        .addSecuritySchemes("cookieAuth",
                                new SecurityScheme()
                                        .type(SecurityScheme.Type.APIKEY)
                                        .in(SecurityScheme.In.COOKIE)
                                        .name("accessToken")
                                        .description("""
                            JWT authentication using the accessToken cookie.
                            Obtain the cookie by logging in through /auth/login
                            or verifying an email through /auth/verify-email.
                            """)
                        )
                )

                // API Groups
                .addTagsItem(new Tag()
                        .name("Authentication")
                        .description("Registration, login, email verification, password reset and session management")
                )

                .addTagsItem(new Tag()
                        .name("Plants")
                        .description("Create, list, retrieve, rename and delete plants")
                )

                .addTagsItem(new Tag()
                        .name("Plant Images")
                        .description("Upload, retrieve image history and delete plant images")
                )

                .addTagsItem(new Tag()
                        .name("Machine Learning")
                        .description("ML service health checks and plant disease predictions")
                )

                .addTagsItem(new Tag()
                        .name("Scans")
                        .description("Create disease scans, retrieve scan history, view details and delete scans")
                );
    }
}
