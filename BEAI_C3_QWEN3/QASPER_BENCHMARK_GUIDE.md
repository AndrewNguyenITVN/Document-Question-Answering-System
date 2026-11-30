# QASPER và MMLongBench: quy trình benchmark RAG của DQAS

Ngày kiểm tra: 10-08-2026

## 1. Thiết kế benchmark được áp dụng

Hệ thống dùng ba phép đo bổ sung cho nhau:

1. **Benchmark công khai chính — QASPER text-answerable primary**: split `validation`, tiếng Anh, 759 câu answerable có evidence văn bản có thể đánh giá công bằng bằng pipeline text-only hiện tại.
2. **Stress test text-only — MMLongBench-Doc Text/Layout**: 182 câu, dùng làm đối chiếu khả năng truy xuất PDF dài và layout.
3. **Stress test tổng thể — MMLongBench-Doc Full**: 1.091 câu. Kết quả chart/figure vẫn được lưu trong breakdown, nhưng không được đưa vào `conclusionAnswerScore` và `conclusionPageHitRate`.

QASPER được Dasigi và cộng sự giới thiệu tại NAACL 2021 với 5.049 câu hỏi trên 1.585 bài báo NLP. Câu hỏi được viết sau khi người hỏi chỉ đọc title/abstract, còn người trả lời đọc full text và đánh dấu evidence. Thiết kế này phù hợp để kiểm tra document-grounded, information-seeking QA hơn bộ 50 câu nội bộ cũ [1]. Dataset card công khai QASPER xác nhận dữ liệu tiếng Anh, giấy phép CC BY 4.0, answer token-F1 và evidence-F1 là hai phép đo chính [2].

## 2. Dữ liệu thực tế đã chuẩn bị

Nguồn: `allenai/qasper`, revision `fdc9d8214fbab5dd782958601db4d678e6934a54`.

- Split: `validation`.
- 281 paper.
- 1.005 câu hỏi.
- 1.850 trang PDF text được dựng cục bộ.
- 759 câu có textual evidence ánh xạ được tới trang.
- 60 câu unanswerable không phụ thuộc figure/table.
- Tổng preset QASPER text-answerable primary: **759 câu**. Có thêm 60 câu unanswerable trong tập text/all để báo cáo riêng, không tính vào primary population.
- 164 câu có evidence figure/table: giữ để phân tích phụ, không tính vào kết luận text-only.
- 22 câu answerable có evidence không ánh xạ được: giữ trong full breakdown, loại khỏi kết luận chính.

QASPER phát hành structured full text thay vì PDF gốc. Hệ thống dựng PDF phân trang ổn định từ title, abstract, section và paragraph, đồng thời lưu ánh xạ paragraph → page. Vì vậy:

- answer token-F1 vẫn đối chiếu trực tiếp với nhiều annotation chính thức;
- Page Hit@K/Citation Page Recall là metric riêng của implementation DQAS trên PDF được dựng;
- kết quả không được mô tả là phép đo OCR hoặc vision;
- source gốc được lưu tại `storage/benchmarks/qasper/dataset/source-validation.json` để tái lập.

## 3. Thinking và độ dài đáp án

Benchmark **không bật thinking**. Cả sinh đáp án và answer extraction đều gửi `think=false`; mỗi run lưu `config.thinkingEnabled=false`, còn status trả `runtime.thinkingEnabled=false`.

Smoke test cho thấy việc trả lời dài không bắt nguồn từ thinking. Với retrieval trúng đúng page, prompt chatbot thường vẫn có thể lấy thêm các chi tiết liên quan và làm token-F1 giảm. Vì vậy eval dùng prompt riêng:

- temperature 0;
- tối đa 96 output token ở bước trả lời và 500 ký tự cho mỗi ranked chunk;
- yêu cầu minimal answer span;
- ưu tiên câu evidence trực tiếp khớp quan hệ subject/action/object của câu hỏi;
- không dùng ví dụ (`for example`, `such as`) làm đáp án nếu câu hỏi không hỏi ví dụ;
- bước extraction tiếp tục rút một giá trị ngắn, không citation.

Thay đổi này chỉ áp dụng cho benchmark. Prompt và hành vi chatbot thường không bị sửa.

## 4. Metric cần báo cáo

### QASPER

- **QASPER token-F1**: token overlap F1, lấy điểm cao nhất trên các human annotations hợp lệ.
- **Page Hit@K**: ít nhất một gold page xuất hiện trong top K.
- **Mean Page Recall**: tỷ lệ gold pages được tìm thấy, tối ưu theo annotation evidence khớp tốt nhất.
- **MRR**: reciprocal rank của gold page đầu tiên.
- **Citation precision/recall**: citation trang của câu trả lời so với gold evidence page.
- Báo riêng `Gold document` và `All indexed PDFs`; không trộn hai chế độ thành một con số.

### MMLongBench-Doc

- Answer metric theo official-style ANLS/accuracy của loại đáp án.
- Báo riêng preset Text/Layout 182 QA.
- Với Full 1.091 QA, dùng `conclusionAnswerScore` và `conclusionPageHitRate` khi kết luận; chart/figure chỉ dùng để nêu giới hạn text-only.

## 5. Quy trình chạy khuyến nghị

Tại `http://localhost:3000/admin/retrieval-eval`:

1. Chọn `QASPER (chính)`.
2. Dataset hiện đã Ready. Đặt `Giới hạn PDF = 0`, bỏ `Re-index`, bấm `Index benchmark PDFs` để index đủ 281 paper. Hiện hệ thống đã smoke-index 1 paper.
3. Chạy retrieval-only trước: bỏ chọn sinh đáp án, QASPER text primary, `Dense top K=15`, `Final top K=8`, Gold document, max QA=0.
4. Chạy end-to-end pilot: bật sinh đáp án, Random seed 42, max QA=50.
5. Sau khi pilot ổn định, chạy đủ 759 QA answerable. Với Ollama local, đây là run dài; có thể hủy giữa token nhờ `Cancel safely`.
6. Chạy lại Dense only với cùng seed/config để đo đóng góp của BGE reranker.
7. Chuyển sang MMLongBench, chạy lần lượt preset Text/Layout 182 QA và Full 1.091 QA.

Mỗi run lưu JSON/CSV, revision dataset, model embeddings, reranker, LLM, cấu hình retrieval, seed và cờ thinking để phục vụ tái lập.

## 6. Smoke test triển khai

- Dataset QASPER: Ready 281/281 paper, 1.005 QA.
- Index: 1 paper thành công, không lỗi.
- Retrieval-only: 3/3 Page Hit@8, Page Recall 100%, MRR 56,67%, trung bình 304,7 ms/câu trên smoke sample.
- End-to-end phát hiện và tái hiện lỗi over-answering khi dùng prompt chung. Prompt benchmark chuyên biệt và context ngắn làm đáp án ngắn hơn, giảm latency trên câu smoke từ khoảng 12,1 giây xuống 9,4 giây, nhưng câu đó vẫn chọn nhầm khái niệm gần nghĩa. Vì vậy chưa có bằng chứng để tuyên bố accuracy tăng trước pilot tối thiểu 50 QA.
- Regression: 34 test Python + 4 subtest pass; Spring Boot test pass; Next.js production build pass.

Smoke sample quá nhỏ, không được dùng làm kết quả luận văn. Kết quả chính chỉ được báo sau khi index đủ corpus và chạy preset theo quy trình trên.

## 7. Tài liệu trích dẫn

[1] Pradeep Dasigi, Kyle Lo, Iz Beltagy, Arman Cohan, Noah A. Smith, and Matt Gardner. 2021. *A Dataset of Information-Seeking Questions and Answers Anchored in Research Papers*. NAACL-HLT 2021, pp. 4599–4610. DOI: 10.18653/v1/2021.naacl-main.365. https://aclanthology.org/2021.naacl-main.365/

[2] Allen Institute for AI. *QASPER Dataset Card*. Hugging Face. https://huggingface.co/datasets/allenai/qasper

[3] Yubo Ma et al. *MMLongBench-Doc: Benchmarking Long-context Document Understanding with Visualizations*. Dataset/code: https://github.com/mayubo2333/MMLongBench-Doc

BibTeX cho QASPER:

```bibtex
@inproceedings{dasigi-etal-2021-dataset,
  title     = {A Dataset of Information-Seeking Questions and Answers Anchored in Research Papers},
  author    = {Dasigi, Pradeep and Lo, Kyle and Beltagy, Iz and Cohan, Arman and Smith, Noah A. and Gardner, Matt},
  booktitle = {Proceedings of NAACL-HLT 2021},
  year      = {2021},
  pages     = {4599--4610},
  doi       = {10.18653/v1/2021.naacl-main.365},
  url       = {https://aclanthology.org/2021.naacl-main.365/}
}
```
