# Báo cáo triển khai Text-first RAG v2

Ngày đánh giá: 2026-08-14  
Phạm vi: PDF có text layer và Markdown, không dùng visual embedding/VLM.

## Kiến trúc được giữ lại

1. Ingest PDF: ưu tiên text layer; OCR chỉ là fallback khi trang có quá ít text.
2. Ingest Markdown: giữ heading hierarchy, paragraph, list, table và fenced code.
3. Dual granularity:
   - Child window khoảng 1.050 ký tự, overlap 160 ký tự dùng cho embedding/search.
   - Parent paragraph/block tối đa khoảng 2.800 ký tự dùng làm context cho LLM.
4. Retrieval: BGE-M3 dense + BM25 + RRF; BGE reranker là tùy chọn và mặc định tắt trên máy hiện tại.
5. Query router: phân loại direct, list, comparison và multi-evidence để điều chỉnh candidate/final Top-K.
6. Context selector: collapse child về parent, loại parent/content trùng và giữ nguyên relevance order.
7. Generator: Ollama `qwen3.5:9b`, thinking OFF. Citation được dựng từ metadata của child khớp nhất.
8. ACL retrieval: tiếp tục filter theo `userId` và danh sách `documentIds`.

## Thành phần đã loại bỏ

- Bounded cross-page graph: không tăng exact evidence hit và chỉ tăng 0,2 điểm F1 trong ablation cũ.
- Forced section-diversity reorder: thay đổi context ở 52/100 câu và làm giảm trung bình 0,0145 F1 trên nhóm bị đổi.
- Các option, metric và nút UI dành riêng cho graph đã được xóa.

OCR fallback, hybrid retrieval, reranker tùy chọn và các benchmark baseline không bị xóa vì vẫn có vai trò độc lập.

## Kết quả QASPER v2 fixed cohort

Cấu hình: 100 câu reliable cross-page, random seed 42, single-document, hybrid RRF, child Top-20, parent Top-10, graph OFF, thinking OFF.

| Chỉ số | Kết quả |
|---|---:|
| Indexed documents | 76 |
| Parent paragraphs | 3.741 |
| Child windows | 3.809 |
| Section coverage | 100% |
| Exact evidence paragraph hit | 85,00% |
| Prompt evidence token recall | 94,56% |
| Page Hit@K | 100,00% |
| Mean page recall | 91,83% |
| Retrieval latency | 79,5 ms/câu |
| Answer-F1 run cuối | 37,73% |
| Generation latency tổng | 4.554 ms/câu |

Run retrieval cuối: `20260814T054848Z-770a82`.  
Run generation cuối: `20260814T053527Z-104dea`.

Answer-F1 của các lần chạy cùng retrieval dao động 37,73–38,77%. Đối chiếu run cuối với run 38,77% cho thấy 99/100 câu có cùng nội dung context và chỉ 5 câu đổi F1; đây là biến thiên của Ollama generation, không phải giảm retrieval.

## Kiểm thử

- BEAI: `80 passed, 4 subtests passed`.
- Spring BE: `BUILD SUCCESSFUL`.
- FE: `npx tsc --noEmit` thành công.
- Health: BEAI dùng `ollama / qwen3.5:9b`; Spring Swagger trả HTTP 200.

## Vận hành

- Tài liệu production đã index trước thay đổi cần **Re-index một lần** để có `parentId`, `parentContent`, `matchedChildContent`, heading path và anchor Markdown.
- QASPER v2 đã index xong, không cần re-index lại.
- Trong phiên chạy này BEAI dùng `127.0.0.1:8001` vì socket Windows cũ giữ cổng 8000; Spring BE đã được chạy với `AI_SERVICE_BASE_URL=http://localhost:8001`. URL người dùng vẫn là `http://localhost:3000`.
