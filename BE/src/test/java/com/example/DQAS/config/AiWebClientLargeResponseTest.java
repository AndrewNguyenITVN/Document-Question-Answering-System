package com.example.DQAS.config;

import static org.assertj.core.api.Assertions.assertThat;

import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Map;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.web.reactive.function.client.WebClient;

class AiWebClientLargeResponseTest {
    // Just over Jackson's default maximum string length of 20,000,000 characters.
    private static final int LARGE_BASE64_LENGTH = 20_054_016;

    private HttpServer server;

    @BeforeEach
    void startServer() throws IOException {
        byte[] body = translationResponse(LARGE_BASE64_LENGTH);
        server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/ai/pdf/translate", exchange -> {
            exchange.getResponseHeaders().add("Content-Type", "application/json");
            exchange.sendResponseHeaders(200, body.length);
            try (OutputStream output = exchange.getResponseBody()) {
                output.write(body);
            }
        });
        server.start();
    }

    @AfterEach
    void stopServer() {
        server.stop(0);
    }

    @Test
    void decodesTranslatedPdfLongerThanJacksonDefaultStringLimit() {
        WebClient client = new AppConfig().aiWebClient("http://127.0.0.1:" + server.getAddress().getPort());

        Map<String, Object> response = client.post().uri("/ai/pdf/translate")
                .retrieve()
                .bodyToMono(new ParameterizedTypeReference<Map<String, Object>>() {})
                .block();

        assertThat(response).isNotNull();
        assertThat((String) response.get("mono")).hasSize(LARGE_BASE64_LENGTH);
    }

    private static byte[] translationResponse(int length) {
        char[] base64 = new char[length];
        Arrays.fill(base64, 'A');
        return ("{\"mono\":\"" + new String(base64) + "\"}").getBytes(StandardCharsets.US_ASCII);
    }
}
