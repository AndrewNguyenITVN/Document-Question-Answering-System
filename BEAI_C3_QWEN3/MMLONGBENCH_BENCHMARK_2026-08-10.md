# Báo cáo benchmark toàn diện DQAS trên MMLongBench-Doc

**Ngày chạy:** 10-08-2026  
**Dataset revision:** `2ff6aa9237fc777b6627dc57a486e9225ac5fb86`  
**Quy mô:** 135/135 PDF, 1.091 câu hỏi, 135/135 PDF đã index  
**Mục đích:** đánh giá có kiểm soát retrieval, reranking, sinh đáp án và citation của hệ thống DQAS.

## 1. Kết luận điều hành

MMLongBench-Doc phù hợp để kiểm thử hệ thống hiện tại, nhưng kết quả phải được gọi là **system-level
RAG evaluation** chứ không phải điểm leaderboard LVLM chính thức. DQAS xử lý PDF thành text/OCR
chunk, truy hồi bằng BGE-M3 và Qdrant, có thể rerank bằng BGE-reranker-v2-m3, sau đó sinh đáp án
bằng `qwen3.5:9b` qua Ollama. Dataset còn chứa chart, figure và quan hệ layout mà pipeline text
không quan sát đầy đủ.

Kết quả chính:

- Trong đúng PDF vàng, Dense đạt Page Hit@5 **70,18%** trên toàn bộ 1.091 QA; thêm reranker tăng
  lên **71,95%**, nhưng latency retrieval tăng từ **26,7 ms** lên **377,7 ms/QA** (xấp xỉ 14,1 lần).
- Khi tìm trên toàn bộ 135 PDF, Dense chỉ đạt Document Hit@5 **67,28%** và Page Hit@5 **50,77%**.
  Đây là phép đo gần chatbot thực tế hơn Gold document.
- Trên cùng 200 câu ngẫu nhiên seed 42 ở open-corpus, reranker tăng Page Hit@5 từ **50,32%** lên
  **56,13%** và không làm mất một hit nào trong so sánh paired, nhưng latency tăng từ **41,6 ms**
  lên **464,7 ms/QA**.
- End-to-end trên 50 câu ngẫu nhiên seed 42 đạt official-style answer accuracy **33,87%** khi giới
  hạn đúng PDF và **33,23%** khi open-corpus sau khi đối chiếu lại scorer chính thức. File run cũ
  lưu 34,57% do numeric-list được ANLS chấm quá rộng. Chênh lệch answer nhỏ này không chứng minh open-corpus
  tốt hơn: open-corpus mất 10 Page Hit và bỏ lỡ đúng PDF ở 12/50 câu; generation có biến thiên và
  mẫu chỉ có 50 câu.
- Nút thắt lớn nhất không chỉ là retrieval. Trong 39 câu answerable của run Gold-document 50 QA,
  có **26 câu đã hit đúng trang nhưng answer score vẫn bằng 0**. Nhóm visual độc quyền chỉ đạt
  khoảng **4,55%** answer score dù Page Hit khoảng **85,71%**. Đây là giới hạn của phép benchmark
  visual đối với pipeline text-only, không đại diện trực tiếp cho câu hỏi văn bản trong một cuốn sách.

**Khuyến nghị tốt nhất theo giới hạn phần cứng hiện tại:** giữ Dense K=15, thử nâng Final K từ 5 lên
8, đa dạng hóa candidate theo trang và mở rộng trang liền kề/section cho câu cross-page. Không bật
reranker thường trực và tạm hoãn page-image/VLM. Đây là hướng text-only có mức tăng retrieval đã đo
được mà không cần thêm model hoặc VRAM.

## 2. Cấu hình và phương pháp

### 2.1 Pipeline được đo

```text
PDF -> PyMuPDF/PaddleOCR -> chunk có page metadata
    -> BGE-M3 -> Qdrant dense retrieval
    -> [tùy cấu hình] BGE-reranker-v2-m3
    -> qwen3.5:9b/Ollama -> answer + citation
```

- Embedding: `BAAI/bge-m3`.
- Reranker: `BAAI/bge-reranker-v2-m3`, batch 16, max length 1.024.
- Vector store: Qdrant collection `dqas_text_chunks`, namespace riêng cho benchmark.
- Generator: `qwen3.5:9b` qua Ollama.
- Chatbot thường vẫn có `RERANKER_ENABLED=false`. Runner benchmark chủ động bật reranker khi chọn
  `dense_rerank` để thực hiện ablation; cờ này không xóa hoặc vô hiệu hóa model trong benchmark.
- Retrieval của RAG được điều phối về CPU để không tranh VRAM với Ollama. Generation dùng GPU.

### 2.2 Hai phạm vi tìm kiếm

- **Gold document / `single_document`:** chỉ tìm trong PDF chứa đáp án. Phép đo này cô lập khả năng
  chọn đúng trang/chunk, nhưng không kiểm tra chọn đúng tài liệu.
- **All indexed PDFs / `open_corpus`:** tìm trong toàn bộ 135 PDF. Đây là cấu hình gần thực tế nhất.
  Page Hit chỉ đúng khi cả tên PDF và số trang đều đúng.

### 2.3 Chỉ số

| Chỉ số | Ý nghĩa |
|---|---|
| Document Hit@K | PDF vàng xuất hiện trong K candidate cuối |
| Page Hit@K | Có ít nhất một trang vàng từ đúng PDF trong K candidate cuối |
| Mean Page Recall | Trung bình tỷ lệ tất cả trang vàng đã lấy được; quan trọng với cross-page |
| MRR | Nghịch đảo hạng của evidence đúng đầu tiên; cao nghĩa là evidence đúng nằm gần đầu |
| Answer accuracy | Điểm official-style theo answer format/ANLS, chỉ có khi chạy Ollama |
| Official-style F1 | Cân bằng answerable recall và predicted-answerable precision |
| Citation precision | Bao nhiêu trang được trích thực sự là trang vàng |
| Citation recall | Bao nhiêu trang vàng đã được citation bao phủ |
| Latency | Tổng thời gian trung bình mỗi QA trong pha đang đo |

Các câu unanswerable không có trang vàng nên không được đưa vào mẫu số page metric. Dấu `–` nghĩa
là chỉ số không áp dụng, không phải 0%. Các run retrieval-only cũ có thể đã lưu 0 trong JSON trước
khi quy tắc N/A được sửa; bảng dưới đây biểu diễn chúng là N/A.

### 2.4 Tính tái lập

- Toàn bộ dataset được dùng khi `maxQuestions=0`.
- Các ablation nhỏ dùng `samplingMode=random`, `sampleSeed=42`; cùng seed tạo đúng cùng tập câu.
- Mỗi run lưu config, summary và kết quả từng câu trong `storage/benchmarks/mmlongbench-doc/runs`.
- Answer scorer là bản local official-style và answer extractor dùng Ollama, vì vậy không được so
  trực tiếp với scorer GPT-4o hoặc leaderboard chính thức.

## 3. Ma trận kết quả

### 3.1 Retrieval-only trên toàn bộ 1.091 QA

| Run | Scope | Retrieval | Dense K -> Final K | Doc Hit | Page Hit | Page Recall | MRR | ms/QA |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `20260810T080015Z-f62390` | Gold PDF | Dense | 15 -> 5 | N/A | 70,18% | 59,38% | 55,01% | 26,7 |
| `20260810T080125Z-50c4a8` | Gold PDF | Dense + rerank | 15 -> 5 | N/A | 71,95% | 61,18% | 57,83% | 377,7 |
| `20260810T082044Z-92ceda` | Gold PDF | Dense + rerank | 30 -> 5 | N/A | 73,02% | 61,87% | 58,58% | 578,8 |
| `20260810T083347Z-3845f4` | 135 PDF | Dense | 15 -> 5 | 67,28% | 50,77% | 43,42% | 41,20% | 36,4 |

Giải thích:

- Reranker K=15 tăng Page Hit **+1,77 điểm phần trăm**, Page Recall **+1,80 điểm** và MRR
  **+2,82 điểm**, nhưng tốn thêm khoảng **351 ms/QA**.
- Trên 845 QA có evidence page, reranker cải thiện hit cho 57 câu và làm giảm 42 câu: lợi ích ròng
  15 câu. Nó giúp nhóm Layout nhiều nhất (+13,68 điểm Page Hit), nhưng hơi giảm Chart/Table.
- Tăng Dense K từ 15 lên 30 trước rerank chỉ thêm **+1,07 điểm Page Hit** và **+0,69 điểm Recall**,
  trong khi latency tăng **53,2%**. Vì vậy K=30 không phù hợp làm mặc định.
- Chuyển từ Gold document sang open-corpus làm Page Hit giảm **19,41 điểm** và cho thấy tầng chọn
  tài liệu là một bottleneck độc lập.

### 3.2 Paired ablation open-corpus, 200 QA ngẫu nhiên seed 42

| Run | Retrieval | Doc Hit | Page Hit | Page Recall | MRR | ms/QA |
|---|---:|---:|---:|---:|---:|---:|
| `20260810T083521Z-f1aa26` | Dense | 71,50% | 50,32% | 43,49% | 43,28% | 41,6 |
| `20260810T083550Z-670c5c` | Dense + rerank | 73,50% | 56,13% | 47,20% | 46,92% | 464,7 |
| Chênh lệch |  | **+2,00 đ** | **+5,81 đ** | **+3,71 đ** | **+3,64 đ** | **x11,2** |

Trong 155 câu có evidence page, reranker cải thiện 9 hit, làm giảm 0 hit và giữ nguyên 146 hit.
Đây là bằng chứng tốt nhất cho thấy reranker có ích ở open-corpus, nhưng chi phí đủ lớn để ưu tiên
**adaptive reranking** thay vì bật vô điều kiện cho mọi câu chat.

### 3.3 End-to-end, cùng 50 QA ngẫu nhiên seed 42

| Run | Scope | Answer acc. | F1 | Answerable acc. | Unanswerable acc. | Doc Hit | Page Hit | Page Recall | Citation P/R | ms/QA |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `20260810T083758Z-d065f1` | Gold PDF | 33,87% | 27,84% | 20,35% | 81,82% | 100% (filtered) | 84,21% | 73,34% | 48,94% / 47,59% | 11.423,0 |
| `20260810T084808Z-0b53e4` | 135 PDF | 33,23% (audit) | 30,68% (stored) | 21,24% (stored) | 81,82% | 76,00% | 57,89% | 50,44% | 46,57% / 41,67% | 12.221,8 |

Doc Hit 100% trong Gold-document là hệ quả của việc đã lọc đúng PDF, không phải thành tích chọn
tài liệu. File lịch sử của run open-corpus ghi 34,57%. Audit scorer phát hiện một prediction list có số
được local ANLS cho điểm một phần dù scorer chính thức yêu cầu exact match; accuracy tương đương
official scorer là 33,23%. F1 và answerable accuracy được ghi là `stored` vì vẫn là số lịch sử và
cần được tạo lại ở run mới nếu cần báo cáo chính thức.

So sánh paired theo file lịch sử cho thấy Gold tốt hơn ở 3 câu, open-corpus tốt hơn ở 3 câu và 44
câu bằng nhau. Sau sửa scorer, Gold cao hơn open-corpus khoảng 0,64 điểm; mức này vẫn quá nhỏ để
kết luận. Trái lại, retrieval cho tín hiệu
rõ: open-corpus mất Page Hit ở 10 câu, không tăng hit ở câu nào và sai PDF ở 12/50 câu.

### 3.4 Audit đối chiếu với phép test 95–98% trước đây

Con số 95–98% trước đây và Answer accuracy của MMLongBench không cùng một đại lượng:

- Bộ cũ chỉ có 50 câu tiếng Việt tự soạn cho một sách Cloud Computing.
- Endpoint cũ không gọi LLM sinh đáp án. `Answer overlap hit` chỉ yêu cầu top-K chunk chứa ít nhất
  28% tập từ khóa của đáp án mẫu.
- Các câu cũ chủ yếu hỏi khái niệm tổng quát, từ khóa đáp án lặp trực tiếp trong một cuốn sách và
  không có annotation trang. Vì vậy 95–98% chỉ chứng minh retrieval tìm được chunk cùng chủ đề.
- MMLongBench chấm prediction cuối, format chính xác, câu không trả lời được, nhiều PDF nhiễu và
  câu cross-page. Đây là bài toán khó hơn đáng kể.

Audit bổ sung trên cùng 200 QA random/seed 42, Dense-only:

| Scope | Final K=5 Page Hit | Final K=8 | Final K=15 |
|---|---:|---:|---:|
| Gold document | 72,26% | 77,42% | 87,10% |
| Open-corpus | 50,32% | 52,90% | 58,06% |

Tăng Final K không làm retrieval chậm đáng kể (khoảng 22–28 ms/QA), nhưng sẽ làm prompt dài hơn.
Final K=8 là cải tiến text-only thực dụng: +5,16 điểm ở Gold và +2,58 điểm ở open-corpus so với K=5.

Kiểm tra index không phát hiện lỗi lệch trang: hệ thống và annotation đều dùng page 1-based; 94%
câu answerable có text không rỗng ở trang vàng. Trong 26 câu Gold-document đã Page Hit nhưng score
0, có 11 câu mà chuỗi đáp án literal nằm trong chunk được gửi cho Qwen, 1 câu đáp án ở chunk khác
cùng trang, và 14 câu không có đáp án literal trong text trích xuất. Không có trường hợp nào trong
mẫu này bị mất đáp án chỉ vì cắt chunk sau mốc 2.500 ký tự.

### 3.5 Vì sao run 20 câu cũ có Page Hit 100% nhưng Answer 25%?

Run `20260809T225410Z-fb1384` dùng 20 câu đầu theo thứ tự dataset, Gold document và chỉ phủ hai
loại tài liệu. Vì vậy nó không phải mẫu đại diện. Page Hit 100% chỉ nói rằng ít nhất một trang vàng
đã lọt vào top 5; Page Recall là 92,86%, nghĩa là vẫn thiếu một số trang trong câu cross-page. LLM
vẫn có thể không đọc được chart/figure, thiếu quan hệ giữa nhiều trang hoặc bị scorer phạt do định
dạng, dẫn tới Answer accuracy 24,96%.

## 4. Phân tích lỗi

### 4.1 Retrieval đúng nhưng generation sai

Trong 39 câu answerable của run Gold 50 QA:

- 32/39 câu có Page Hit.
- 24/39 câu có đủ toàn bộ gold pages.
- 26/39 câu có Page Hit nhưng answer score bằng 0.
- 18/39 câu đã đủ toàn bộ gold pages nhưng score vẫn bằng 0.
- 11/39 câu answerable không sinh được citation.

Theo nhóm độc quyền:

| Nhóm | QA | Answer score | Page Hit | Hit nhưng score 0 |
|---|---:|---:|---:|---:|
| Chart/Figure | 22 | 4,55% | 85,71% | 17 |
| Table | 7 | 57,14% | 100,00% | 3 |
| Text/Layout | 10 | 29,35% | 70,00% | 6 |

Ba ví dụ điển hình:

1. **Visual:** câu hỏi yêu cầu bước cuối của figure ở đầu trang 5. Hệ thống truy hồi đúng trang 5
   và sinh câu diễn đạt gần đúng, nhưng OCR chunk của candidate vàng rỗng và prediction thiếu định
   dạng đánh số chính xác. Đây vừa là lỗi modality vừa cho thấy ANLS có thể tạo false negative về
   ngữ nghĩa.
2. **Table/cross-page:** đáp án cần danh sách slide `[14, 15, 16, 17, 18, 19]`; top 5 chỉ lấy được
   một phần các trang và model trả `Not answerable`. Tăng K cố định sẽ thêm noise; nên mở rộng theo
   cấu trúc slide/section hoặc evidence sufficiency.
3. **Text/layout:** câu hỏi số bước trao đổi dữ liệu qua USB cần hai trang 56–57; hệ thống chỉ lấy
   trang 56 và trả `Not answerable`. Đây là lỗi cross-page expansion.

### 4.2 Open-corpus sai tài liệu trước khi sai trang

Full open-corpus Dense có Document Hit 67,28% nhưng Page Hit 50,77%. Có hai khoảng mất mát:

1. khoảng 32,72% QA không đưa đúng PDF vào final top 5;
2. ngay cả khi đúng PDF xuất hiện, evidence page đúng vẫn có thể không vào top 5.

Do đó chỉ tối ưu prompt hoặc LLM sẽ không giải quyết hết lỗi. Hệ thống cần hybrid retrieval cho
thực thể/con số chính xác và reranking thích ứng ở tầng chọn tài liệu.

### 4.3 Giới hạn của scorer

Scorer local tuân theo answer format và ANLS gần giao thức công khai, nhưng không phải semantic
judge. Một câu diễn đạt cùng ý vẫn có thể nhận 0 nếu khác chuỗi đủ nhiều hoặc thiếu định dạng bắt
buộc. Khi viết luận văn nên báo đồng thời answer score, retrieval metrics và phân tích lỗi định tính;
không dùng một mình answer accuracy để kết luận chất lượng RAG.

## 5. Đề xuất cập nhật hệ thống

### P0 — Đã thực hiện trong đợt benchmark này

- Hoàn tất index 135/135 PDF. Lỗi `RAR.pdf` do unpaired Unicode surrogate đã được khử an toàn trước
  khi serialize JSON.
- Thêm random sampling tái lập bằng seed; mặc định UI là Random/42.
- Retrieval-only trả N/A cho answer/citation metrics thay vì hiển thị 0%.
- Đồng bộ numeric-list, float và exact-string scorer với mã scorer chính thức; thêm regression test
  để list số sai không còn được ANLS cho điểm một phần.
- Open-corpus Page Hit bắt buộc đúng cả PDF và page; bổ sung Document Hit@K.
- Checkpoint writer trên Windows dùng temp file duy nhất và retry atomic replace để tránh mất run
  dài do file lock.
- Bổ sung ngay trên UI phần giải thích chỉ số, Gold document, All indexed PDFs và dấu N/A.
- Các thay đổi chỉ nằm trong module benchmark/sanitize chung, không đổi collection hay dữ liệu chat
  nghiệp vụ đã xây trước đó.

### P1 — Ưu tiên cao nhất trong giới hạn phần cứng: tối ưu text-only

1. Nâng Final K mặc định từ 5 lên 8, vẫn giữ Dense K=15. Paired diagnostic cho thấy Page Hit tăng
   +5,16 điểm ở Gold-document và +2,58 điểm ở open-corpus, trong khi retrieval latency gần như
   không đổi. Cần đo thêm generation latency vì prompt sẽ dài hơn.
2. Trước khi chọn Final K, chỉ giữ chunk tốt nhất của mỗi `(document, page)` rồi mới lấy thêm chunk
   trùng trang nếu còn chỗ. Hiện 20–31% câu bị ít nhất một slot trùng trang; mô phỏng unique-page
   top 5 tăng Page Hit khoảng +1,29 điểm ở Gold và +0,65 điểm ở open-corpus.
3. Với câu cross-page, mở rộng trang liền kề/cùng section sau khi có hit đầu tiên thay vì xử lý ảnh.
4. Giữ context trong giới hạn `num_ctx=12288`; ghi số token thực tế để tránh Final K=8 làm prompt
   vượt ngân sách.

Nhánh page-image/VLM được hoãn theo giới hạn RTX 3060 12 GB và thời gian xử lý của dự án. Điểm nhóm
visual sẽ tiếp tục được báo cáo như một giới hạn có chủ ý của cấu hình text-only, không dùng nó để
kết luận chatbot văn bản thông thường kém.

### P2 — Adaptive reranker, không bật thường trực

- Giữ chatbot thường `RERANKER_ENABLED=false` trong lúc chưa có router để bảo toàn latency.
- Bật reranker khi `open_corpus`, margin giữa các dense score thấp, câu có thực thể mơ hồ, hoặc
  evidence sufficiency thấp.
- Dùng Dense K=15, Final K=8 làm ứng viên mặc định sau khi xác nhận generation latency; K=30 chỉ là
  chế độ diagnostic/high-recall.
- Thêm threshold/router vào benchmark và so paired trên cùng sample seed.

Kỳ vọng theo số đo hiện tại: nhận phần lớn mức tăng +5,81 điểm Page Hit của open-corpus nhưng tránh
trả chi phí x11,2 ở các câu dễ. Đây là giả thuyết cần benchmark sau triển khai, chưa phải kết quả đã
được chứng minh.

### P3 — Table và cross-page có cấu trúc

- Lưu song song Markdown/text hiện tại và JSON có `row`, `column`, `cell`, `unit`, `page`, `bbox`.
- Chunk theo table/section/slide thay vì chỉ theo độ dài; giữ parent-child ID.
- Khi một trang hit nhưng evidence chưa đủ, mở rộng trang liền kề hoặc cùng section/table thay vì
  tăng K toàn cục.
- Thêm calculator/validator cho list, integer, percentage và phép tổng hợp bảng.

TabRAG cho thấy biểu diễn JSON bảo toàn quan hệ hàng-cột-đơn vị tốt hơn Markdown/text. LAD-RAG cung
cấp mô hình tham chiếu cho neural index + symbolic layout graph và dynamic retrieval.

### P4 — Hybrid retrieval cho open-corpus

- Bổ sung sparse/BM25 cho tên riêng, mã, con số và exact phrase.
- Hợp nhất dense và sparse bằng RRF; rerank tập ứng viên đã hợp nhất khi router yêu cầu.
- Đo riêng Document Hit@K và Page Hit@K. Mục tiêu đầu tiên là nâng Document Hit@5 khỏi 67,28%.

### P5 — Citation vùng bằng chứng

- Giữ citation trang hiện tại; khi cần triển khai click, bổ sung `bbox` và deep link PDF viewer.
- Đo page citation trước, sau đó thêm region IoU/recall. SciEGQA là tham chiếu trực tiếp cho semantic
  evidence grounding cấp vùng.
- Việc UI citation hiện chưa mở khi click là chủ ý sản phẩm của dự án, không phải lỗi benchmark và
  không cần bật trước khi bạn muốn triển khai viewer.

## 6. Quy trình benchmark khuyến nghị từ nay

1. **Smoke retrieval:** Random/42, 50 QA, Gold document, generation off.
2. **Ablation retrieval:** cùng Random/42, 200 QA, All indexed PDFs, chạy Dense rồi Dense+reranker.
3. **Full retrieval regression:** 1.091 QA, All indexed PDFs, generation off.
4. **End-to-end release check:** cùng Random/42, tối thiểu 50–100 QA, generation on.
5. Với thay đổi VLM/router quan trọng, chạy ít nhất 3 seed hoặc lặp generation và báo mean ± std.
6. Lưu run JSON/CSV cùng Git commit, dataset SHA, model/tag, phần cứng và config.

Không nên chạy generation cho cả 1.091 câu ở mỗi lần sửa nhỏ: với khoảng 12,2 giây/QA, một lượt có
thể mất xấp xỉ 3,7 giờ. Retrieval-only toàn tập mới là regression test thường xuyên hợp lý.

## 7. Đoạn mô tả có thể dùng trong luận văn

> Hệ thống được đánh giá theo giao thức system-level RAG trên MMLongBench-Doc với 135 tài liệu và
> 1.091 câu hỏi. Tài liệu được xử lý bởi cùng pipeline PDF/OCR/chunking của hệ thống, biểu diễn bằng
> BGE-M3 và lưu trên Qdrant. Chúng tôi thực hiện ablation giữa dense retrieval và
> BGE-reranker-v2-m3, báo cáo Document Hit@K, Page Hit@K, Page Recall@K, MRR, answer accuracy/F1 và
> citation precision/recall. Để tách lỗi chọn tài liệu khỏi lỗi chọn trang, thí nghiệm gồm cả chế độ
> giới hạn trong tài liệu vàng và open-corpus trên toàn bộ tài liệu đã index. Các phép đo sinh đáp án
> dùng Qwen chạy cục bộ qua Ollama và scorer official-style; do không dùng đúng answer extractor của
> leaderboard, kết quả không được coi là trực tiếp tương đương điểm LVLM chính thức.

> Ablation retrieval cho thấy reranker cải thiện rõ hơn ở bối cảnh open-corpus: trên cùng 200 câu
> ngẫu nhiên seed 42, Page Hit@5 tăng từ 50,32% lên 56,13%, nhưng latency tăng từ 41,6 lên 464,7
> ms/câu. Với giới hạn phần cứng của hệ thống, reranker không được bật thường trực; hướng tối ưu
> ưu tiên là tăng Final K từ 5 lên 8, đa dạng hóa candidate theo trang và mở rộng evidence theo
> section/trang liền kề.

## 8. Paper tham khảo và cách gắn vào luận điểm

1. Tobias Schimanski et al., **“pdfQA: Diverse, Challenging, and Realistic Question Answering over
   PDFs,”** arXiv:2601.02285, 2026. Dùng để biện minh việc đánh giá pipeline PDF thực tế và phân tầng
   lỗi theo modality/độ phức tạp. [PDF gốc](../paper/04-pdfqa/original.pdf).
2. Wenhan Yu et al., **“SciEGQA: A Dataset for Scientific Evidence-Grounded Question Answering and
   Reasoning,”** arXiv:2511.15090, 2025. Dùng cho citation/evidence grounding cấp bbox.
   [PDF gốc](../paper/06-sci-egqa/original.pdf).
3. Sensen Gao et al., **“Scaling Beyond Context: A Survey of Multimodal Retrieval-Augmented
   Generation for Document Understanding,”** arXiv:2510.15253, 2025. Dùng làm taxonomy text-image-
   table-layout và phần related work. [PDF gốc](../paper/12-scaling-beyond-context-survey/original.pdf).
4. Jiashu Yang et al., **“AutoThinkRAG: Complexity-Aware Control of Retrieval-Augmented Reasoning
   for Image-Text Interaction,”** arXiv:2603.05551, 2026. Dùng cho router độ phức tạp và adaptive
   compute. [PDF gốc](../paper/15-autothinkrag/original.pdf).
5. Xiangyu Peng et al., **“UniDoc-Bench: A Unified Benchmark for Document-Centric Multimodal RAG,”**
   arXiv:2510.03663, 2025. Dùng cho ablation text-only/visual/fusion và đánh giá cùng candidate pool.
   [PDF gốc](../paper/17-unidoc-bench/original.pdf).
6. Jacob Si et al., **“TabRAG: Improving Tabular Document Question Answering for Retrieval Augmented
   Generation via Structured Representations,”** arXiv:2511.06582, 2025. Dùng cho JSON table và
   cell provenance. [PDF gốc](../paper/19-tab-rag/original.pdf).
7. Zhivar Sourati et al., **“LAD-RAG: Layout-aware Dynamic RAG for Visually-Rich Document
   Understanding,”** arXiv:2510.07233, 2025. Dùng cho layout graph và dynamic retrieval.
   [PDF gốc](../paper/21-lad-rag/original.pdf).
8. Ryota Tanaka et al., **“VDocRAG: Retrieval-Augmented Generation over Visually-Rich Documents,”**
   arXiv:2504.09795, 2025. Dùng cho baseline page-image/visual document retrieval.
   [PDF gốc](../paper/25-vdocrag/original.pdf).

## 9. Hạn chế của báo cáo

- End-to-end mới chạy một sample 50 câu và một seed; chưa có mean ± standard deviation.
- Qwen/Ollama và answer extractor local có thể tạo biến thiên, đồng thời scorer chuỗi không đánh giá
  đầy đủ tương đương ngữ nghĩa.
- Dataset thiên về tiếng Anh và tài liệu giàu visual; không thay thế một bộ test tiếng Việt theo
  miền dữ liệu người dùng thực tế.
- Không có VLM/page-image route tại thời điểm đo, nên điểm visual phản ánh giới hạn kiến trúc hiện
  tại chứ không phải giới hạn của MMLongBench-Doc.
- MMLongBench-Doc dùng cho nghiên cứu, phi thương mại (CC BY-NC 4.0); cần giữ thông tin giấy phép
  khi phân phối dataset hoặc artifact benchmark.
