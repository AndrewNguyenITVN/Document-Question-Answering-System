# Báo cáo tích hợp MMLongBench-Doc cho DQAS

> Báo cáo kết quả thực nghiệm mới nhất ngày 10-08-2026: xem
> [MMLONGBENCH_BENCHMARK_2026-08-10.md](MMLONGBENCH_BENCHMARK_2026-08-10.md).

## Kết luận

MMLongBench-Doc vẫn phù hợp để benchmark DQAS, đặc biệt cho bốn năng lực mà hệ thống hiện tại
cần đo: truy hồi đúng trang trong PDF dài, tổng hợp bằng chứng nhiều trang, phát hiện câu hỏi không
có đáp án và tạo citation đúng trang. Tập chính thức có 135 PDF, 1.091 QA, trung bình 47,5 trang và
21.214 token mỗi tài liệu; 33% câu hỏi cần bằng chứng nhiều trang và 22,5% là unanswerable [1].

Tuy nhiên, kết quả DQAS phải được trình bày là **system-level RAG evaluation trên
MMLongBench-Doc**, không phải điểm leaderboard LVLM chính thức. Lý do: DQAS hiện truy hồi text/OCR
theo chunk, trong khi benchmark còn có table, chart và figure; giao thức chính thức dùng ba giai
đoạn và GPT-4o để rút câu trả lời dài thành prediction ngắn [1]. Bản tích hợp này dùng Ollama cục bộ
cho bước rút đáp án để toàn bộ benchmark miễn phí, nên chỉ là `official-style` và cần ghi rõ khi báo
cáo.

## Đối chiếu với kiến trúc hiện tại

| Yêu cầu benchmark | Thành phần DQAS được kiểm tra | Trạng thái |
|---|---|---|
| PDF dài, nhiều trang | PyMuPDF/PaddleOCR và chunk metadata `pageNumber` | Phù hợp; cả hai dùng số trang 1-based |
| Truy hồi theo tài liệu | BGE-M3 → Qdrant cosine search | Đã đo bằng Hit@K, Recall@K, MRR |
| Reranking | BGE reranker v2-m3 | Có ablation `dense` và `dense_rerank` |
| Sinh đáp án | Ollama/Qwen qua đúng RAG prompt hiện tại | Đã chạy end-to-end |
| Citation | Citation dạng `[file, page X]` | Đã đo precision/recall theo trang vàng |
| Cross-page | Nhiều evidence page cho một QA | Có breakdown và page recall |
| Unanswerable | Gold `Not answerable` | Có accuracy riêng để đo hallucination |
| Chart/figure | OCR text, chưa có visual embedding theo trang | Chạy được nhưng là nhóm hạn chế đã biết |

`RERANKER_ENABLED=false` chỉ làm chatbot nghiệp vụ bỏ qua bước cross-encoder sau dense retrieval.
Nó không có nghĩa model BGE reranker bị xóa. Runner benchmark cho phép chủ động chọn
`Dense + reranker` để chạy model này và chọn `Dense only` làm baseline, bất kể cờ của chatbot.
Nhờ đó có thể báo cáo trực tiếp mức cải thiện hoặc suy giảm do reranker.

## Phạm vi triển khai

- Dataset được tải từ repository Hugging Face chính thức [2] vào
  `storage/benchmarks/mmlongbench-doc/dataset`.
- Commit SHA của dataset tại lúc tải được lưu trong `dataset-meta.json` để kết quả có thể tái lập.
- Downloader lấy đủ 1.091 QA qua Hugging Face dataset API. Nếu Xet/LFS báo sai kích thước cho một
  PDF, chỉ file tạm lỗi được bỏ và PDF còn thiếu được lấy từ commit GitHub chính thức; cả hai SHA
  đều được lưu. Trạng thái chỉ là `Ready` khi đủ 135 tên PDF được QA tham chiếu và toàn bộ PDF mở
  được bằng PyMuPDF.
- 135 PDF được index bằng đúng `DocumentProcessor`, BGE-M3 và Qdrant hiện tại.
- Dữ liệu benchmark nằm trong Qdrant namespace `benchmark:mmlongbench-doc`; không tạo document,
  chunk hay user giả trong PostgreSQL.
- Job download/index/run chạy nền, có progress, cancel an toàn, lỗi từng PDF và trạng thái cuối.
- End-to-end benchmark chạy hai pha: toàn bộ retrieval/reranking dùng GPU trước, sau đó mới chuyển
  GPU đúng một lần sang Ollama. Nút hủy được kiểm tra giữa các bước retrieval và giữa từng token;
  riêng HTTP stream của benchmark có abort handle trước cả response header nên có thể shutdown
  đúng socket đang chạy mà không dừng Ollama hay ảnh hưởng request chatbot khác.
- Có hai phạm vi retrieval:
  - `single_document`: chỉ tìm trong PDF vàng; đo chất lượng tìm trang/chunk.
  - `open_corpus`: tìm trong tất cả PDF đã index; đo cả chọn đúng tài liệu và đúng trang.
- Có các subset `all`, `text/layout`, `table`, `chart/figure`, `answerable`, `unanswerable`.
- Mỗi run lưu JSON đầy đủ, metadata nhẹ cho polling và CSV đối chiếu từng QA.
- Java BE proxy toàn bộ endpoint dưới `/api/admin/**`; FE không gọi thẳng BEAI, do đó giữ kiểm soát
  JWT/role `ADMIN`.

## Chỉ số được báo cáo

### Retrieval

- **Page Hit@K**: tỷ lệ QA có ít nhất một trang vàng xuất hiện trong các chunk cuối.
- **Page Recall@K**: số trang vàng truy hồi được chia tổng số trang vàng. Chỉ số này quan trọng hơn
  Hit@K với câu cross-page.
- **MRR**: nghịch đảo thứ hạng của chunk đầu tiên thuộc một trang vàng.
- Các câu unanswerable hoặc annotation thiếu `evidence_pages` không được đưa vào mẫu số page metric.

### Answer

- `Int`: so khớp số nguyên.
- `Float`: hỗ trợ biểu diễn phần trăm và sai số tương đối 1%.
- `Str`/`None`: exact match cho định dạng đặc biệt, còn lại dùng ANLS với ngưỡng 0,5.
- `List`: chuẩn hóa, không phụ thuộc thứ tự rồi chấm từng phần tử.
- **Answer accuracy** và **F1** được tính theo cách gần giao thức scorer công khai [3].
- Báo cáo tách answerable/unanswerable để không che khuất hallucination.

### Citation và hiệu năng

- Citation precision/recall so các số trang trong citation sinh ra với `evidence_pages`.
- Latency tách embedding, Qdrant search, reranking, generation, extraction và tổng thời gian.
- Breakdown theo evidence source, document type và answer format giúp xác định nguyên nhân lỗi.

### Thẩm định tối ưu cục bộ (09-08-2026)

- Pipeline cũ đổi GPU qua lại sau từng QA làm reranker rơi về CPU; một số lượt rerank mất khoảng
  38–45 giây và latency trung bình của smoke run là 47.812 ms/QA.
- Pipeline hai pha đo trên cùng máy đưa rerank về khoảng 121–250 ms và latency trung bình còn khoảng
  10.205 ms/QA trong smoke run hai câu, tức nhanh hơn xấp xỉ 4,7 lần. Đây là số đo triển khai cục bộ,
  không phải điểm leaderboard và cần báo kèm phần cứng/cấu hình khi dùng trong luận văn.
- Run kiểm chứng `20260809T152829Z-6fbfa5` hoàn thành end-to-end, prediction đúng và
  `answerScore=1.0`; latency thành phần là embedding 34 ms, search 17 ms, rerank 250 ms,
  generation 6.765 ms và extraction 2.588 ms.
- Với transport Ollama có thể hủy riêng cho benchmark, API Cancel phản hồi trong 3 ms và worker
  chuyển sang `cancelled` sau khoảng 1.277 ms ở run `20260809T152902Z-89e9a1`, không tạo lỗi và
  không dừng Ollama hay request chatbot khác.

## Cách chạy và cách trích kết quả

1. Chạy Qdrant, Ollama, BEAI, Java BE và FE như bình thường.
2. Đăng nhập admin, mở `/admin/retrieval-eval`.
3. Tải dataset (~662 MB theo trang Hugging Face hiện tại [2]).
4. Index trước một số PDF để smoke test; sau đó đặt giới hạn PDF bằng 0 để index đủ 135 PDF.
5. Chạy 50 QA với `dense`, lặp lại cùng cấu hình bằng `dense_rerank`.
6. Khi pipeline ổn định, đặt Max QA = 0 và chạy toàn tập. Không chạy hai job GPU nặng đồng thời.
7. Xuất JSON/CSV, lưu cùng commit/config/model và thời điểm chạy.

Mẫu mô tả trong luận văn:

> Hệ thống được đánh giá trên MMLongBench-Doc ở chế độ system-level RAG. Các PDF được xử lý bởi
> cùng pipeline OCR/chunking dùng trong triển khai, truy hồi bằng BGE-M3 trên Qdrant và tùy cấu hình
> được xếp hạng lại bằng BGE-reranker-v2-m3. Chúng tôi báo cáo Page Hit@K, Page Recall@K, MRR,
> answer accuracy/F1 và citation precision/recall. Do hệ thống dùng Ollama cục bộ thay GPT-4o cho
> bước rút đáp án, điểm answer là official-style và không được so sánh trực tiếp với leaderboard
> LVLM chính thức.

## Hạn chế và cải tiến tiếp theo

1. Bổ sung page-image embedding hoặc VLM để truy hồi chart/figure; sau đó so sánh breakdown visual
   trước và sau thay đổi.
2. Thêm hybrid dense+sparse/BM25 cho mã, tên riêng, con số và exact terms.
3. Tối ưu chunking table/layout và thêm parent-child retrieval cho cross-page.
4. Chạy ít nhất ba lần cấu hình có generation, báo cáo trung bình/độ lệch vì LLM vẫn có biến thiên.
5. Nếu cần nộp leaderboard chính thức, dùng đúng revision, prompt, ba giai đoạn và answer extractor
   do tác giả quy định thay vì coi score local này là tương đương.

## Tài liệu tham khảo

[1] Y. Ma et al., “MMLongBench-Doc: Benchmarking Long-context Document Understanding with
Visualizations,” arXiv:2407.01523, 2024. https://arxiv.org/abs/2407.01523

[2] MMLongBench-Doc official dataset, Hugging Face.
https://huggingface.co/datasets/yubo2333/MMLongBench-Doc

[3] MMLongBench-Doc official evaluation scorer.
https://github.com/mayubo2333/MMLongBench-Doc/blob/main/eval/eval_score.py

[4] MMLongBench-Doc official source repository and citation/license notice.
https://github.com/mayubo2333/MMLongBench-Doc
