package com.example.DQAS.client;

import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.exception.ApiException;
import java.io.IOException;
import java.util.List;
import java.util.Map;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.MediaType;
import org.springframework.http.HttpStatus;
import org.springframework.http.client.MultipartBodyBuilder;
import org.springframework.stereotype.Component;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.reactive.function.client.ClientResponse;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

@Component
public class AiClient {
    private final WebClient webClient;

    public AiClient(WebClient aiWebClient) {
        this.webClient = aiWebClient;
    }

    public AiProcessResponse processDocument(AiProcessRequest request) {
        return webClient.post().uri("/ai/documents/process")
                .bodyValue(request)
                .retrieve()
                .onStatus(status -> status.value() == 409, AiClient::gpuBusy)
                .bodyToMono(AiProcessResponse.class)
                .block();
    }

    public AiAskResponse ask(AiAskRequest request) {
        return webClient.post().uri("/ai/rag/ask")
                .bodyValue(request)
                .retrieve()
                .onStatus(status -> status.value() == 409, AiClient::gpuBusy)
                .bodyToMono(AiAskResponse.class)
                .block();
    }

    public Flux<String> askStream(AiAskRequest request) {
        return webClient.post().uri("/ai/rag/ask-stream")
                .accept(MediaType.APPLICATION_NDJSON)
                .bodyValue(request)
                .retrieve()
                .onStatus(status -> status.value() == 409, AiClient::gpuBusy)
                .bodyToFlux(String.class);
    }

    public void deleteDocumentIndex(AiDeleteIndexRequest request) {
        webClient.post().uri("/ai/documents/delete-index")
                .bodyValue(request)
                .retrieve()
                .bodyToMono(AiDeleteIndexResponse.class)
                .block();
    }

    public Map<String, Object> translationServices() {
        return webClient.get().uri("/ai/pdf/translation-services")
                .retrieve()
                .bodyToMono(new ParameterizedTypeReference<Map<String, Object>>() {})
                .block();
    }

    public Map<String, Object> translationServiceModels(String service) {
        return webClient.get().uri("/ai/pdf/translation-services/{service}/models", service)
                .retrieve()
                .bodyToMono(new ParameterizedTypeReference<Map<String, Object>>() {})
                .block();
    }

    public Map<String, Object> translatePdf(MultipartFile file, PdfTranslationRequest request) throws IOException {
        MultipartBodyBuilder body = new MultipartBodyBuilder();
        body.part("file", new ByteArrayResource(file.getBytes()) {
            @Override
            public String getFilename() {
                return file.getOriginalFilename();
            }
        }).contentType(MediaType.APPLICATION_PDF);
        body.part("lang_in", request.langIn());
        body.part("lang_out", request.langOut());
        body.part("service", request.service());
        body.part("thread", request.thread());
        body.part("output_format", request.outputFormat());
        body.part("skip_subset_fonts", request.skipSubsetFonts());
        body.part("return_type", request.returnType());
        if (request.model() != null && !request.model().isBlank()) {
            body.part("model", request.model());
        }
        if (request.apiKey() != null && !request.apiKey().isBlank()) {
            body.part("api_key", request.apiKey());
        }

        return webClient.post().uri("/ai/pdf/translate")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .bodyValue(body.build())
                .retrieve()
                .bodyToMono(new ParameterizedTypeReference<Map<String, Object>>() {})
                .block();
    }

    public Map<String, Object> gpuTaskStatus() {
        return webClient.get().uri("/ai/gpu/status")
                .retrieve()
                .onStatus(status -> status.value() == 409, AiClient::gpuBusy)
                .bodyToMono(new ParameterizedTypeReference<Map<String, Object>>() {})
                .block();
    }

    public Map<String, Object> benchmarkStatus(String suite) {
        return benchmarkGet("/ai/benchmarks/" + suite + "/status");
    }

    public Map<String, Object> benchmarkDownload(String suite, Map<String, Object> request) {
        return benchmarkPost("/ai/benchmarks/" + suite + "/download", request);
    }

    public Map<String, Object> benchmarkIndex(String suite, Map<String, Object> request) {
        return benchmarkPost("/ai/benchmarks/" + suite + "/index", request);
    }

    public Map<String, Object> benchmarkRun(String suite, Map<String, Object> request) {
        return benchmarkPost("/ai/benchmarks/" + suite + "/runs", request);
    }

    public Map<String, Object> benchmarkResume(String suite, String runId) {
        return benchmarkPost("/ai/benchmarks/" + suite + "/runs/" + runId + "/resume", Map.of());
    }

    public Map<String, Object> benchmarkCancel(String suite) {
        return benchmarkPost("/ai/benchmarks/" + suite + "/cancel", Map.of());
    }

    public List<Map<String, Object>> benchmarkRuns(String suite) {
        return webClient.get().uri("/ai/benchmarks/{suite}/runs", suite)
                .retrieve()
                .bodyToMono(new ParameterizedTypeReference<List<Map<String, Object>>>() {})
                .block();
    }

    public Map<String, Object> benchmarkRun(String suite, String runId) {
        return webClient.get().uri("/ai/benchmarks/{suite}/runs/{runId}", suite, runId)
                .retrieve()
                .bodyToMono(new ParameterizedTypeReference<Map<String, Object>>() {})
                .block();
    }

    public byte[] benchmarkExport(String suite, String runId, String format) {
        return webClient.get()
                .uri(builder -> builder.path("/ai/benchmarks/{suite}/runs/{runId}/export")
                        .queryParam("format", format).build(suite, runId))
                .retrieve()
                .bodyToMono(byte[].class)
                .block();
    }

    private Map<String, Object> benchmarkGet(String uri) {
        return webClient.get().uri(uri)
                .retrieve()
                .bodyToMono(new ParameterizedTypeReference<Map<String, Object>>() {})
                .block();
    }

    private Map<String, Object> benchmarkPost(String uri, Map<String, Object> request) {
        return webClient.post().uri(uri)
                .bodyValue(request)
                .retrieve()
                .onStatus(status -> status.value() == 409, AiClient::gpuBusy)
                .bodyToMono(new ParameterizedTypeReference<Map<String, Object>>() {})
                .block();
    }

    public Map<String, Object> translateMarkdown(MultipartFile file, MarkdownTranslationRequest request) throws IOException {
        MultipartBodyBuilder body = new MultipartBodyBuilder();
        body.part("file", new ByteArrayResource(file.getBytes()) {
            @Override
            public String getFilename() {
                return file.getOriginalFilename();
            }
        }).contentType(MediaType.parseMediaType("text/markdown"));
        body.part("lang_in", request.langIn());
        body.part("lang_out", request.langOut());
        body.part("service", request.service());
        body.part("thread", request.thread());
        body.part("return_type", request.returnType());
        if (request.model() != null && !request.model().isBlank()) {
            body.part("model", request.model());
        }
        if (request.apiKey() != null && !request.apiKey().isBlank()) {
            body.part("api_key", request.apiKey());
        }

        return webClient.post().uri("/ai/markdown/translate")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .bodyValue(body.build())
                .retrieve()
                .onStatus(status -> status.value() == 409, AiClient::gpuBusy)
                .bodyToMono(new ParameterizedTypeReference<Map<String, Object>>() {})
                .block();
    }

    private static Mono<? extends Throwable> gpuBusy(ClientResponse response) {
        return response.releaseBody().then(Mono.just(new ApiException(
                HttpStatus.CONFLICT,
                "GPU is busy with another AI task. Wait for the active translation, RAG, or indexing task to finish."
        )));
    }
}
