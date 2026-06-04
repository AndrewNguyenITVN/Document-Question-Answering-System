package com.example.DQAS.client;

import com.example.DQAS.dto.ApiDtos.*;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Flux;

@Component
public class AiClient {
    private final WebClient webClient;

    public AiClient(WebClient aiWebClient) { this.webClient = aiWebClient; }

    public AiProcessResponse processDocument(AiProcessRequest request) {
        return webClient.post().uri("/ai/documents/process")
                .bodyValue(request)
                .retrieve()
                .bodyToMono(AiProcessResponse.class)
                .block();
    }

    public AiAskResponse ask(AiAskRequest request) {
        return webClient.post().uri("/ai/rag/ask")
                .bodyValue(request)
                .retrieve()
                .bodyToMono(AiAskResponse.class)
                .block();
    }

    public Flux<String> askStream(AiAskRequest request) {
        return webClient.post().uri("/ai/rag/ask-stream")
                .accept(MediaType.APPLICATION_NDJSON)
                .bodyValue(request)
                .retrieve()
                .bodyToFlux(String.class);
    }

    public void deleteDocumentIndex(AiDeleteIndexRequest request) {
        webClient.post().uri("/ai/documents/delete-index")
                .bodyValue(request)
                .retrieve()
                .bodyToMono(AiDeleteIndexResponse.class)
                .block();
    }
}
