package com.example.DQAS.controller;

import com.example.DQAS.client.AiClient;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/admin/benchmarks/{suite:mmlongbench|qasper|qasper-v2|scifact|rgb}")
public class BenchmarkController {
    private final AiClient ai;

    public BenchmarkController(AiClient ai) {
        this.ai = ai;
    }

    @GetMapping("/status")
    public Map<String, Object> status(@PathVariable String suite) {
        return ai.benchmarkStatus(suite);
    }

    @PostMapping("/download")
    public Map<String, Object> download(@PathVariable String suite, @RequestBody(required = false) Map<String, Object> request) {
        return ai.benchmarkDownload(suite, request == null ? Map.of() : request);
    }

    @PostMapping("/index")
    public Map<String, Object> index(@PathVariable String suite, @RequestBody(required = false) Map<String, Object> request) {
        return ai.benchmarkIndex(suite, request == null ? Map.of() : request);
    }

    @PostMapping("/runs")
    public Map<String, Object> run(@PathVariable String suite, @RequestBody Map<String, Object> request) {
        return ai.benchmarkRun(suite, request);
    }

    @PostMapping("/runs/{runId}/resume")
    public Map<String, Object> resume(@PathVariable String suite, @PathVariable String runId) {
        return ai.benchmarkResume(suite, runId);
    }

    @PostMapping("/cancel")
    public Map<String, Object> cancel(@PathVariable String suite) {
        return ai.benchmarkCancel(suite);
    }

    @GetMapping("/runs")
    public List<Map<String, Object>> runs(@PathVariable String suite) {
        return ai.benchmarkRuns(suite);
    }

    @GetMapping("/runs/{runId}")
    public Map<String, Object> run(@PathVariable String suite, @PathVariable String runId) {
        return ai.benchmarkRun(suite, runId);
    }

    @GetMapping("/runs/{runId}/export")
    public ResponseEntity<byte[]> export(
            @PathVariable String suite,
            @PathVariable String runId,
            @RequestParam(defaultValue = "json") String format
    ) {
        boolean csv = "csv".equalsIgnoreCase(format);
        MediaType mediaType = csv ? MediaType.parseMediaType("text/csv") : MediaType.APPLICATION_JSON;
        String filename = suite + "-" + runId + (csv ? ".csv" : ".json");
        ContentDisposition disposition = ContentDisposition.attachment()
                .filename(filename, StandardCharsets.UTF_8)
                .build();
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION, disposition.toString())
                .contentType(mediaType)
                .body(ai.benchmarkExport(suite, runId, format));
    }
}
