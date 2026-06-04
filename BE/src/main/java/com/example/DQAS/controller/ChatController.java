package com.example.DQAS.controller;

import com.example.DQAS.dto.ApiDtos.*;
import com.example.DQAS.security.CurrentUser;
import com.example.DQAS.service.ChatService;
import jakarta.validation.Valid;
import java.util.List;
import org.springframework.http.MediaType;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.servlet.mvc.method.annotation.StreamingResponseBody;

@RestController
@RequestMapping("/api/chats")
public class ChatController {
    private final ChatService chats;

    public ChatController(ChatService chats) { this.chats = chats; }

    @GetMapping
    public List<ChatSessionResponse> list(@AuthenticationPrincipal CurrentUser current) { return chats.list(current.user); }

    @PostMapping
    public ChatSessionResponse create(@Valid @RequestBody CreateChatSessionRequest request, @AuthenticationPrincipal CurrentUser current) {
        return chats.create(request, current.user);
    }

    @GetMapping("/{id}/messages")
    public List<ChatMessageResponse> messages(@PathVariable Long id, @AuthenticationPrincipal CurrentUser current) {
        return chats.messages(id, current.user);
    }

    @PostMapping("/{id}/ask")
    public ChatMessageResponse ask(@PathVariable Long id, @Valid @RequestBody AskRequest request,
                                   @AuthenticationPrincipal CurrentUser current) {
        return chats.ask(id, request, current.user);
    }

    @PatchMapping("/{id}")
    public ChatSessionResponse update(@PathVariable Long id, @Valid @RequestBody UpdateChatSessionRequest request,
                                      @AuthenticationPrincipal CurrentUser current) {
        return chats.update(id, request, current.user);
    }

    @PutMapping("/{id}/rename")
    public ChatSessionResponse rename(@PathVariable Long id, @Valid @RequestBody UpdateChatSessionRequest request,
                                      @AuthenticationPrincipal CurrentUser current) {
        return chats.update(id, request, current.user);
    }

    @PostMapping(value = "/{id}/ask-stream", produces = MediaType.APPLICATION_NDJSON_VALUE)
    public StreamingResponseBody askStream(@PathVariable Long id, @Valid @RequestBody AskRequest request,
                                           @AuthenticationPrincipal CurrentUser current) {
        return chats.askStream(id, request, current.user);
    }

    @DeleteMapping("/{id}")
    public void delete(@PathVariable Long id, @AuthenticationPrincipal CurrentUser current) { chats.delete(id, current.user); }
}
