package com.example.DQAS.service;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class ChatServiceTest {
    @Test
    void untitledChatUsesAStablePlaceholder() {
        assertEquals("Cuộc trò chuyện mới", ChatService.UNTITLED_CHAT_TITLE);
    }

    @Test
    void titleFromQuestionNormalizesWhitespace() {
        assertEquals("Đây là câu hỏi đầu tiên", ChatService.titleFromQuestion("  Đây  là\n câu hỏi đầu tiên  "));
    }

    @Test
    void titleFromQuestionLimitsUnicodeCodePoints() {
        String question = "😀".repeat(51);
        assertEquals("😀".repeat(50) + "…", ChatService.titleFromQuestion(question));
    }
}
