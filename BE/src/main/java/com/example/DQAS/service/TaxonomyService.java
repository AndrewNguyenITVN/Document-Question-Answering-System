package com.example.DQAS.service;

import com.example.DQAS.domain.*;
import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.exception.ApiException;
import com.example.DQAS.repository.*;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@Transactional(readOnly = true)
public class TaxonomyService {
    private final CategoryRepository categories;
    private final TagRepository tags;

    public TaxonomyService(CategoryRepository categories, TagRepository tags) {
        this.categories = categories;
        this.tags = tags;
    }

    public List<CategoryResponse> categories() { return categories.findAll().stream().map(CategoryResponse::from).toList(); }
    public List<TagResponse> tags() { return tags.findAll().stream().map(TagResponse::from).toList(); }

    @Transactional
    public CategoryResponse createCategory(CategoryRequest request) {
        categories.findByNameIgnoreCase(request.name()).ifPresent(c -> { throw new ApiException(HttpStatus.CONFLICT, "Category exists"); });
        Category c = new Category();
        c.name = request.name();
        c.description = request.description();
        return CategoryResponse.from(categories.save(c));
    }

    @Transactional
    public CategoryResponse updateCategory(Long id, CategoryRequest request) {
        Category c = categories.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Category not found"));
        c.name = request.name();
        c.description = request.description();
        return CategoryResponse.from(c);
    }

    public void deleteCategory(Long id) { categories.deleteById(id); }

    @Transactional
    public TagResponse createTag(TagRequest request) {
        tags.findByNameIgnoreCase(request.name()).ifPresent(t -> { throw new ApiException(HttpStatus.CONFLICT, "Tag exists"); });
        Tag t = new Tag();
        t.name = request.name();
        return TagResponse.from(tags.save(t));
    }

    @Transactional
    public TagResponse updateTag(Long id, TagRequest request) {
        Tag t = tags.findById(id).orElseThrow(() -> new ApiException(HttpStatus.NOT_FOUND, "Tag not found"));
        t.name = request.name();
        return TagResponse.from(t);
    }

    public void deleteTag(Long id) { tags.deleteById(id); }
}
