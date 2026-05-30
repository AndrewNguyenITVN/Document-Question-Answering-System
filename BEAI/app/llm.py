import requests

from app.config import Settings
from app.schemas import ChatHistoryMessage, ChunkMetadata


class OllamaClient:
    def __init__(self, settings: Settings):
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_model

    def answer(
        self,
        question: str,
        contexts: list[tuple[ChunkMetadata, float]],
        history: list[ChatHistoryMessage],
        thinking: bool = False,
    ) -> str:
        prompt = self._build_prompt(question, contexts, history)
        response = requests.post(
            f"{self.base_url}/api/generate",
            json={"model": self.model, "prompt": prompt, "stream": False, "think": thinking},
            timeout=120,
        )
        response.raise_for_status()
        data = response.json()
        return str(data.get("response", "")).strip()

    @staticmethod
    def _build_prompt(question: str, contexts: list[tuple[ChunkMetadata, float]], history: list[ChatHistoryMessage]) -> str:
        context_text = "\n\n".join(
            f"[Nguồn {i}] Tài liệu: {m.documentName or m.documentId}, trang {m.pageNumber}, đoạn {m.chunkIndex}, điểm {score:.4f}\n{m.excerpt}"
            for i, (m, score) in enumerate(contexts, start=1)
        )
        history_text = "\n".join(f"{h.role}: {h.content}" for h in history[-6:])
        return f"""Bạn là trợ lý hỏi đáp tài liệu nội bộ. Chỉ trả lời dựa trên phần ngữ cảnh được cung cấp.
Nếu ngữ cảnh không có thông tin để trả lời, hãy trả lời đúng câu:
"Không tìm thấy thông tin này trong tài liệu đã chọn."

Lịch sử hội thoại:
{history_text or "(không có)"}

Ngữ cảnh tài liệu:
{context_text}

Câu hỏi:
{question}

Yêu cầu trả lời:
- Trả lời bằng tiếng Việt, đúng trọng tâm.
- Không bịa thông tin ngoài ngữ cảnh.
- Khi phù hợp, nhắc tới trang hoặc tài liệu liên quan.
"""
