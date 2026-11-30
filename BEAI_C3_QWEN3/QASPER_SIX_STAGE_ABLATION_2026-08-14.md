# Báo cáo ablation 6 giai đoạn cho RAG text-only

Ngày thực nghiệm: 14-08-2026. Benchmark: QASPER validation, `evidenceSource=text`, single-document, retrieval-only, 100 câu random tái lập với `sampleSeed=42`, BGE-M3 và Qdrant. Không có request nào được gửi tới Gemini trong các phép đo này.

## 1. Giao thức và tiêu chí quyết định

- Baseline cố định: Dense, candidate Top-K=15, final Top-K=8.
- Mẫu câu hỏi giống hệt giữa các ablation: 100 câu, random seed 42.
- Retrieval-only không có Answer-F1/Primary score; các chỉ số quyết định là MRR, exact evidence paragraph hit, prompt-visible evidence recall và chi phí context.
- Một thay đổi chỉ được bật trong pipeline chính khi có lợi ích đo được hoặc bảo đảm cấu trúc/provenance mà không làm giảm điểm.
- Các prototype giảm metric được loại khỏi đường chạy hiện tại, nhưng run JSON vẫn được giữ làm bằng chứng ablation.

## 2. Kết quả định lượng

| Giai đoạn / cấu hình | Run ID | MRR | Exact paragraph hit | Prompt-visible evidence recall | Avg effective final K | Quyết định |
|---|---|---:|---:|---:|---:|---|
| Baseline Dense | `20260814T015636Z-a4265a` | 59,11% | 86,00% | 92,82% | 8,0 | Mốc đối chiếu |
| 1A. BM25 + BGE-M3 + RRF | `20260814T020532Z-bfe70b` | **59,68%** | 86,00% | 92,82% | 8,0 | **Giữ** |
| 1B. Parent-child | `20260814T020609Z-76d059` | 59,68% | 86,00% | 92,80% | 8,0 | Loại: không thêm lợi ích |
| 1C. Sentence evidence selector | `20260814T020643Z-8defaf` | 59,68% | **29,00%** | **83,57%** | 8,0 | **Loại** |
| 2. Structural graph message passing | `20260814T020857Z-f0bbe7` | **58,14%** | 85,00% | 92,77% | 8,0 | **Loại** |
| 3. Hybrid + query router | `20260814T021154Z-5a2512` | **59,68%** | 86,00% | 92,57% | **6,4** | **Giữ** |
| 4. Router + sufficiency expansion | `20260814T021432Z-9bb91d` | 59,68% | 86,00% | 92,57% | 6,5 | Loại: 5% query mở rộng nhưng không tăng metric |

Page Hit@K, mean page recall và retrieved evidence token recall đều đạt 100% trong các run trên. Vì các chỉ số cấp trang đã bão hòa, MRR và exact paragraph hit có sức phân biệt tốt hơn.

Không nên so sánh tuyệt đối latency giữa các dòng vì model/cache được warm ở thời điểm khác nhau. Lợi ích hiệu năng chắc chắn của router là giảm final context trung bình từ 8,0 xuống 6,4 chunk (20%) mà không giảm MRR hoặc exact paragraph hit.

## 3. Kết luận từng giai đoạn

### Giai đoạn 1 — Hybrid retrieval và evidence selection

BM25 được hợp nhất với BGE-M3 bằng Reciprocal Rank Fusion, `k=60`, trọng số 0,5/0,5. MRR tăng 0,57 điểm phần trăm và các metric evidence không giảm, nên hybrid được dùng cho chatbot và preset QASPER.

Parent-child không cải thiện do index QASPER hiện tại chủ yếu là page chunk; nhiều chunk không có `sectionKey`. Sentence selector làm mất evidence khi cắt nội dung trước khi chấm, vì vậy hai prototype này đã bị gỡ khỏi code vận hành.

Liên hệ nghiên cứu: MoDora [3], survey Scaling Beyond Context [12] và LAD-RAG [21] ủng hộ multi-granularity/cấu trúc. Thực nghiệm này cho thấy kỹ thuật chỉ có ích khi metadata cấu trúc đủ tốt; không nên áp dụng máy móc lên page chunk.

### Giai đoạn 2 — Structural graph nhẹ

Prototype tạo cạnh same-section/same-page/adjacent và truyền score một bước. MRR giảm 1,54 điểm phần trăm so với hybrid, nên đã bị loại. Kết quả không phủ định DMAP [14] hay LAD-RAG [21]; nó chỉ chứng minh index hiện tại chưa đủ section/layout fidelity để graph tạo giá trị.

### Giai đoạn 3 — Query Complexity Router

Router luật, không dùng LLM/GPU, phân lớp Simple/Moderate/Complex theo dạng Yes/No, độ dài và dấu hiệu multi-evidence. Trên mẫu 100 câu: 80 Simple, 20 Moderate, 0 Complex. Simple dùng 12 candidate/6 final; Moderate giữ 15/8; Complex dự phòng 20/10.

MRR và exact paragraph hit giữ nguyên trong khi context giảm 20%, nên được bật mặc định. Đây là phiên bản nhẹ, giải thích được của tư tưởng complexity-aware trong pdfQA [4], AutoThinkRAG [15] và adaptive depth của MARL-RAGDoc [16].

### Giai đoạn 4 — Evidence sufficiency gate

Gate dùng độ phủ từ khóa câu hỏi trong evidence và chỉ cho phép một lần mở rộng. Nó kích hoạt 5/100 câu nhưng không tăng metric, do đó đã bị gỡ. Quyết định này tuân theo tinh thần bounded search/reflection của DocDancer [2] và DMAP [14], nhưng tránh thêm vòng lặp khi không có bằng chứng thực nghiệm.

### Giai đoạn 5 — Bảng dạng text + JSON + provenance

Mỗi bảng mới/re-index được lưu đồng thời:

- `embeddingText`: câu theo hàng, lặp lại tên cột để BGE-M3 hiểu quan hệ hàng-cột;
- `structuredRows` và `structuredRecords`: JSON bảo toàn cell;
- `tableMarkdown`: bản hiển thị;
- `provenance`: documentId, pageNumber, tableIndex và bbox.

Audit trên 25 bảng thật từ 3 PDF MMLongBench giữ đủ 156/156 ô thân bảng trong embedding text, cell retention 100%. Unit test cũng xác nhận header trùng tên được phân biệt và ragged row không mất vị trí. Thay đổi được giữ theo TabRAG [19]. Tài liệu đã index trước ngày triển khai cần re-index để nhận biểu diễn mới; hệ thống không tự động re-index nhằm tránh tải máy ngoài ý muốn.

### Giai đoạn 6 — Answer envelope, validator và citation metadata

Benchmark output có cấu trúc:

```json
{
  "answer": "...",
  "evidenceChunkIds": ["..."],
  "answerType": "yes_no|numeric|list|short_span|abstractive|unanswerable",
  "valid": true
}
```

Citation được dựng từ metadata chunk, không yêu cầu LLM tự viết citation và không đi vào chuỗi chấm F1. Validator đầu tiên ép mọi câu `How many/How much` về số đã làm F1 giảm 46,79% xuống 46,51%, nên luật đó bị loại. Validator bảo thủ cuối cùng được kiểm tra offline trên đủ 759 output của run `20260811T044716Z-ff70bd`: F1 giữ nguyên 46,79%, 0 câu bị giảm. Nó chỉ ép kiểu khi chắc chắn và giữ nguyên answer khi không chắc. Cách báo cáo answer correctness song song evidence grounding phù hợp với SciEGQA [6].

## 4. Pipeline được giữ

```text
PDF/OCR
  -> chunk văn bản hoặc bảng text+JSON+provenance
  -> BGE-M3 dense retrieval
  -> BM25 lexical retrieval
  -> RRF(k=60)
  -> query router chọn candidate/final K
  -> generator hiện có (thinking OFF trong benchmark)
  -> answer validator bảo thủ
  -> citation dựng từ metadata evidence
```

BGE reranker vẫn tắt trong chatbot (`RERANKER_ENABLED=false`) vì các run trước cho thấy chậm trên CPU và không tăng điểm QASPER. Hybrid và adaptive router được bật mặc định; không có VLM/visual embedding được thêm.

## 5. Cách tái lập

Trên trang `/admin/retrieval-eval`, chọn QASPER và preset **QASPER retrieval 100 random (seed 42)**. Preset sử dụng:

```json
{
  "retrievalMode": "hybrid_rrf",
  "topK": 15,
  "finalTopK": 8,
  "evidenceSource": "text",
  "maxQuestions": 100,
  "samplingMode": "random",
  "sampleSeed": 42,
  "generateAnswers": false,
  "adaptiveRouting": true
}
```

Primary score để trống là đúng với retrieval-only; xem MRR, exact evidence paragraph hit và prompt-visible evidence recall. Muốn chấm Answer-F1 mới bật generation, nhưng việc đó gọi generator và tốn thời gian/chi phí.

## 6. Tài liệu tham khảo dùng cho quyết định thiết kế

2. Q. Zhang et al., “DocDancer: Towards Agentic Document-Grounded Information Seeking,” 2026, arXiv:2601.05163. Bản lưu: `paper/02-docdancer/original.pdf`.
3. B. Xu et al., “MoDora: Tree-Based Semi-Structured Document Analysis System,” 2026, arXiv:2602.23061. Bản lưu: `paper/03-modora/original.pdf`.
4. T. Schimanski et al., “pdfQA: Diverse, Challenging, and Realistic Question Answering over PDFs,” 2026, arXiv:2601.02285. Bản lưu: `paper/04-pdfqa/original.pdf`.
6. W. Yu et al., “SciEGQA: A Dataset for Scientific Evidence-Grounded Question Answering and Reasoning,” 2025, arXiv:2511.15090. Bản lưu: `paper/06-sci-egqa/original.pdf`.
12. S. Gao et al., “Scaling Beyond Context: A Survey of Multimodal Retrieval-Augmented Generation for Document Understanding,” 2025, arXiv:2510.15253. Bản lưu: `paper/12-scaling-beyond-context-survey/original.pdf`.
13. X. Zhang, “Roles of MLLMs in Visually Rich Document Retrieval for RAG: A Survey,” 2025, arXiv:2601.03262. Bản lưu: `paper/13-mllm-roles-vrd-retrieval-survey/original.pdf`.
14. S. Fu et al., “DMAP: Human-Aligned Structural Document Map for Multimodal Document Understanding,” 2026, arXiv:2601.18203. Bản lưu: `paper/14-dmap/original.pdf`.
15. J. Yang et al., “AutoThinkRAG: Complexity-Aware Control of Retrieval-Augmented Reasoning for Image-Text Interaction,” 2026, arXiv:2603.05551. Bản lưu: `paper/15-autothinkrag/original.pdf`.
16. Y. Qian et al., “Hierarchical Multi-Agent Reinforcement Learning for Retrieval-Augmented Industrial Document Question Answering,” 2026, DOI:10.1038/s41598-026-41684-z. Bản lưu: `paper/16-marl-ragdoc/original.pdf`.
19. J. Si et al., “TabRAG: Improving Tabular Document Question Answering for Retrieval Augmented Generation via Structured Representations,” 2025, arXiv:2511.06582. Bản lưu: `paper/19-tab-rag/original.pdf`.
21. Z. Sourati et al., “LAD-RAG: Layout-aware Dynamic RAG for Visually-Rich Document Understanding,” 2025, arXiv:2510.07233. Bản lưu: `paper/21-lad-rag/original.pdf`.

Các đường dẫn/metadata trên được lấy từ `paper/catalog.json`; khi nộp luận văn nên xuất BibTeX/APA từ trang arXiv/DOI tương ứng và kiểm tra lại quy định trích dẫn của trường.
