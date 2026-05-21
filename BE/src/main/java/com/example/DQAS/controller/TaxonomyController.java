package com.example.DQAS.controller;

import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.service.TaxonomyService;
import jakarta.validation.Valid;
import java.util.List;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api")
public class TaxonomyController {
    private final TaxonomyService service;

    public TaxonomyController(TaxonomyService service) { this.service = service; }

    @GetMapping("/categories")
    public List<CategoryResponse> categories() { return service.categories(); }

    @PostMapping("/categories")
    @PreAuthorize("hasRole('ADMIN')")
    public CategoryResponse createCategory(@Valid @RequestBody CategoryRequest request) { return service.createCategory(request); }

    @PutMapping("/categories/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public CategoryResponse updateCategory(@PathVariable Long id, @Valid @RequestBody CategoryRequest request) {
        return service.updateCategory(id, request);
    }

    @DeleteMapping("/categories/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public void deleteCategory(@PathVariable Long id) { service.deleteCategory(id); }

    @GetMapping("/tags")
    public List<TagResponse> tags() { return service.tags(); }

    @PostMapping("/tags")
    @PreAuthorize("hasRole('ADMIN')")
    public TagResponse createTag(@Valid @RequestBody TagRequest request) { return service.createTag(request); }

    @PutMapping("/tags/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public TagResponse updateTag(@PathVariable Long id, @Valid @RequestBody TagRequest request) { return service.updateTag(id, request); }

    @DeleteMapping("/tags/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public void deleteTag(@PathVariable Long id) { service.deleteTag(id); }
}
