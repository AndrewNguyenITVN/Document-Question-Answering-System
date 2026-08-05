package com.example.DQAS.config;

import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.Components;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.security.SecurityRequirement;
import io.swagger.v3.oas.models.security.SecurityScheme;
import java.nio.file.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.*;
import org.springframework.web.reactive.function.client.ExchangeStrategies;
import org.springframework.web.reactive.function.client.WebClient;

@Configuration
public class AppConfig {
    @Bean
    WebClient aiWebClient(@Value("${app.ai.base-url}") String baseUrl) {
        ExchangeStrategies strategies = ExchangeStrategies.builder()
                .codecs(configurer -> configurer.defaultCodecs().maxInMemorySize(128 * 1024 * 1024))
                .build();
        return WebClient.builder().baseUrl(baseUrl).exchangeStrategies(strategies).build();
    }

    @Bean
    Path storageRoot(@Value("${app.storage.root}") String root) throws Exception {
        Path path = Paths.get(root).toAbsolutePath().normalize();
        Files.createDirectories(path);
        return path;
    }

    @Bean
    OpenAPI openAPI() {
        String bearerScheme = "bearerAuth";
        return new OpenAPI()
                .info(new Info()
                        .title("DQAS Business API")
                        .version("1.0.0")
                        .description("Internal multimodal document QA business API. Login first, then use Authorize with the returned JWT."))
                .addSecurityItem(new SecurityRequirement().addList(bearerScheme))
                .components(new Components().addSecuritySchemes(bearerScheme,
                        new SecurityScheme()
                                .name(bearerScheme)
                                .type(SecurityScheme.Type.HTTP)
                                .scheme("bearer")
                                .bearerFormat("JWT")));
    }
}
