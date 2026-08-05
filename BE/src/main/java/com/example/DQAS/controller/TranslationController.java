package com.example.DQAS.controller;

import com.example.DQAS.client.AiClient;
import com.example.DQAS.dto.ApiDtos.MarkdownTranslationRequest;
import com.example.DQAS.dto.ApiDtos.PdfTranslationRequest;
import java.io.IOException;
import java.util.Map;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RequestPart;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

@RestController
@RequestMapping("/api/translations")
public class TranslationController {
    private final AiClient aiClient;

    public TranslationController(AiClient aiClient) {
        this.aiClient = aiClient;
    }

    @GetMapping({"/services", "/pdf/services"})
    public Map<String, Object> services() {
        return aiClient.translationServices();
    }

    @GetMapping({"/services/{service}/models", "/pdf/services/{service}/models"})
    public Map<String, Object> serviceModels(@PathVariable String service) {
        return aiClient.translationServiceModels(service);
    }

    @GetMapping("/gpu-status")
    public Map<String, Object> gpuStatus() {
        return aiClient.gpuTaskStatus();
    }

    @PostMapping(value = "/pdf", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public Map<String, Object> translatePdf(
            @RequestPart MultipartFile file,
            @RequestParam(defaultValue = "en") String langIn,
            @RequestParam(defaultValue = "vi") String langOut,
            @RequestParam(defaultValue = "google") String service,
            @RequestParam(required = false) String model,
            @RequestParam(required = false) String apiKey,
            @RequestParam(defaultValue = "4") Integer thread,
            @RequestParam(defaultValue = "both") String outputFormat,
            @RequestParam(defaultValue = "false") Boolean skipSubsetFonts,
            @RequestParam(defaultValue = "base64") String returnType
    ) throws IOException {
        PdfTranslationRequest request = new PdfTranslationRequest(
                langIn,
                langOut,
                service,
                model,
                apiKey,
                thread,
                outputFormat,
                skipSubsetFonts,
                returnType
        );
        return aiClient.translatePdf(file, request);
    }

    @PostMapping(value = "/markdown", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public Map<String, Object> translateMarkdown(
            @RequestPart MultipartFile file,
            @RequestParam(defaultValue = "en") String langIn,
            @RequestParam(defaultValue = "vi") String langOut,
            @RequestParam(defaultValue = "google") String service,
            @RequestParam(required = false) String model,
            @RequestParam(required = false) String apiKey,
            @RequestParam(defaultValue = "4") Integer thread,
            @RequestParam(defaultValue = "base64") String returnType
    ) throws IOException {
        MarkdownTranslationRequest request = new MarkdownTranslationRequest(
                langIn,
                langOut,
                service,
                model,
                apiKey,
                thread,
                returnType
        );
        return aiClient.translateMarkdown(file, request);
    }
}
