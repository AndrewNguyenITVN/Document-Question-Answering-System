# Báo cáo triển khai và kiểm chứng bộ benchmark Text RAG

Ngày kiểm chứng: 11/08/2026  
Hệ thống: BGE-M3 + Qdrant + BGE-reranker-v2-m3 (ablation) + Qwen3.5 9B/Ollama  
Phạm vi kết luận: RAG thuần văn bản; không tuyên bố năng lực visual retrieval.

## Cập nhật kết quả chốt ngày 11/08/2026

Mục này thay thế các nhận định "tạm thời/cần chạy tiếp" ở phần lịch sử bên dưới.

### QASPER Text-only Answerable — kết quả chính cuối luận văn

Run `20260811T044716Z-ff70bd` đã hoàn tất đủ **759/759** câu sau khi resume từ checkpoint:

| Chỉ số | Kết quả |
|---|---:|
| QASPER token-level Answer-F1 (primary) | **46,80%** |
| Document Hit@K | 100,00% |
| Page Hit@K | 99,74% |
| Mean page recall | 99,47% |
| Retrieved evidence token recall | 99,96% |
| Prompt-visible evidence token recall | 93,94% |
| Exact evidence paragraph hit | 81,69% |
| Mean truncation loss | 6,02% |

Cấu hình: BGE-M3 dense, Top 15 → Final 8, gold-document scope, retrieved page context,
Qwen3.5 9B, thinking OFF, temperature 0, ordered population. Đây là điểm end-to-end chính;
không được thay nó bằng Page Hit@K. Gold-evidence oracle 200 câu trước đó đạt 64,49%, nên nút
thắt còn lại chủ yếu là evidence-to-answer/generator, không phải document/page retrieval.

Run bị mất kết nối Ollama ở câu 665 đã được tiếp tục bằng cơ chế resume mới. Resume chỉ dựng lại
context và sinh 95 câu còn thiếu, giữ nguyên 664 kết quả đã checkpoint, sau đó ghi lại trạng thái
`completed`. Nút **Resume** hiện có trên trang admin cho run `failed/cancelled` có generation.

### BEIR SciFact — hybrid được giữ lại

Run pipeline chính thức `20260811T065421Z-364482`, 300/300 query:

| Phương pháp | nDCG@10 | MAP@10 | Recall@10 | Recall@100 | MRR@10 |
|---|---:|---:|---:|---:|---:|
| BGE-M3 dense (`20260811T034037Z-2b9066`) | 0,6437 | 0,5924 | 0,7834 | 0,9037 | 0,6083 |
| BM25 + BGE-M3 + RRF(k=60) | **0,6818** | **0,6341** | **0,8106** | **0,9503** | **0,6481** |

Hybrid vượt mốc quyết định 0,665 nDCG@10 nên được giữ trong benchmark SciFact. Nó không gọi
Ollama và không dùng BGE cross-encoder; vì vậy phù hợp phần cứng hiện tại hơn dense + CPU reranker.

### Ablation cải tiến QASPER đã loại

| Thử nghiệm | Candidate | Baseline cùng câu | Quyết định |
|---|---:|---:|---|
| Evidence selector 1.200 ký tự/page, 40 câu đối chiếu | 44,13% | 51,73% | Loại; mất quá nhiều evidence |
| Ép câu “How many” thành kiểu Int, đủ 20 câu | 33,33% | 51,87% | Loại; QASPER thường cần đơn vị/nhiều lượng |
| Final Top K = 5, 35 câu đối chiếu | 43,03% | 51,73% | Loại; giảm 8,70 điểm F1 |
| Verify-and-correct bằng lượt LLM thứ hai, 20 câu đối chiếu | 40,18% | 47,16% | Loại; model thường sửa đáp án đúng thành sai |

Các thử nghiệm yếu được lưu để báo cáo ablation nhưng không trở thành cấu hình mặc định. Cấu hình
QASPER chính tiếp tục dùng full page context và Final Top K = 8.

## 1. Kết luận nhanh

Bộ bốn benchmark được giữ lại vì mỗi bộ đo một tầng khác nhau và không làm thay đổi collection
chatbot hiện tại:

| Vai trò | Benchmark giữ lại | Điểm dùng trong báo cáo |
|---|---|---|
| QA đầu-cuối chính | QASPER text-answerable | Answer-F1; retrieval/evidence/citation báo riêng |
| Retriever chuẩn hóa | BEIR SciFact test | nDCG@10, MAP@10, Recall@10/100, P@10, MRR@10 |
| Robustness generator | RGB English | Bốn track riêng; macro chỉ là diagnostic |
| Stress test PDF phụ | MMLongBench Text/Layout | ANLS/accuracy và Page Hit@K; không trộn visual vào kết luận chính |

Không giữ SciFact + cross-encoder làm cấu hình chính. Trên CPU, rerank 100 candidate không hoàn
thành một query sau hơn 75 giây; cascade top 20 vẫn hơn 30 giây/query. Hai run thử không hoàn chỉnh
đã được xóa. SciFact vì thế được khóa dense-only; QASPER/MMLongBench vẫn giữ nút reranker để tái
hiện ablation đã có.

## 2. Kết quả thực nghiệm thật

### 2.1. QASPER text-answerable

Một lỗi tập đánh giá đã được phát hiện và sửa: con số 819 trước đây gồm 759 câu text-answerable và
60 câu unanswerable. Preset chính hiện lọc đúng 759 câu answerable. Unanswerable vẫn chạy được bằng
filter riêng hoặc `all`, nhưng không đi vào điểm kết luận text-answerable.

| Run | QA | Cấu hình | Kết quả |
|---|---:|---|---|
| `20260811T040000Z-67987d` | 759 | Dense, Top15 → Final8, gold document, retrieval-only | Page Hit@K 99,74%; mean page recall 99,47%; MRR 64,76%; retrieved evidence token recall 99,96%; prompt-visible recall 93,94%; exact paragraph hit 81,69%; truncation loss 6,02% |
| `20260811T020946Z-0192f2` | 50 | Dense, retrieved context, Ollama | Answer-F1 54,20% |
| `20260810T152139Z-0142c2` | 200 | Dense, retrieved context, Ollama | Answer-F1 47,89%; answerable F1 49,62% |
| `20260810T161306Z-785b1c` | 200 | Gold-evidence oracle, Ollama | Answer-F1 64,49% |

Run retrieval đầy đủ chứng minh retriever gần như luôn đưa evidence đúng vào candidate/prompt. Khoảng
cách từ 49,62% end-to-end tới 64,49% oracle cho thấy generator và cách chuyển evidence thành đáp án
ngắn vẫn là nút thắt chính. Answer-F1 54,20% trên 50 câu là kết quả cải tiến đáng khích lệ nhưng chưa
đủ mẫu để thay con số 200 câu trong kết luận. Cần chạy đủ 759 câu với `generateAnswers=true` trước
khi chốt điểm Answer-F1 cuối luận văn.

Artifacts:

- `storage/benchmarks/qasper/runs/20260811T040000Z-67987d.json`
- `storage/benchmarks/qasper/runs/20260811T040000Z-67987d.csv`

### 2.2. BEIR SciFact open-corpus

Dataset chính thức: 5.183 abstract, 300 test query; mỗi title + abstract là một document và được index
vào collection riêng `benchmark_beir_scifact`. Ollama không được gọi.

Run `20260811T034037Z-2b9066`, dense-only, candidate depth 100:

| Metric | Kết quả |
|---|---:|
| nDCG@10 (primary) | 64,3662% |
| MAP@10 | 59,2396% |
| Recall@10 | 78,3444% |
| Recall@100 | 90,3667% |
| Precision@10 | 8,8000% |
| MRR@10 | 60,8271% |
| Mean latency/query | 127,64 ms |

Kết quả này hợp lý và không có dấu hiệu scorer bị lỗi. BEIR paper báo SciFact BM25 nDCG@10 khoảng
66,5%; dense BGE-M3 hiện thấp hơn khoảng 2,13 điểm tuyệt đối. Vì vậy hệ thống có retriever dense khá
tốt nhưng chưa được phép tuyên bố vượt baseline lexical. Đây là bằng chứng trực tiếp cho ablation
BM25 + dense + RRF trong collection benchmark trước khi cân nhắc đưa hybrid vào chatbot.

Artifacts:

- `storage/benchmarks/beir-scifact/runs/20260811T034037Z-2b9066.json`
- `storage/benchmarks/beir-scifact/runs/20260811T034037Z-2b9066.csv`

### 2.3. RGB English robustness

RGB dùng controlled passages chính thức, thinking OFF, temperature 0.0. Nó cố ý không gọi embedding,
Qdrant hoặc reranker vì retrieval sẽ làm thay đổi tỷ lệ positive/noise của paper.

Run `20260811T034401Z-a70a6a`: 80 mẫu cân bằng, 20 mẫu/track, 5 passages, noise rate 0.8:

| Track | Accuracy |
|---|---:|
| Noise robustness | 90% |
| Negative rejection | 85% |
| Information integration | 90% |
| Counterfactual robustness | 60% |
| Macro diagnostic | 81,25% |

Counterfactual là điểm yếu thật: model luôn phát hiện cụm “factual errors” trong 20/20 mẫu, nhưng chỉ
đưa ra đúng đáp án trong 60%. Một số lỗi là model cảnh báo context sai rồi vẫn lặp lại chính giá trị
giả. Không nên biến macro 81,25% thành “official RGB leaderboard score”: đây là một cấu hình 80 mẫu,
không phải toàn bộ sweep qua mọi noise/correct rate trong paper.

Artifacts:

- `storage/benchmarks/rgb-english/runs/20260811T034401Z-a70a6a.json`
- `storage/benchmarks/rgb-english/runs/20260811T034401Z-a70a6a.csv`

### 2.4. MMLongBench Text/Layout

Giữ làm stress test phụ. Run retrieval-only 182 câu `20260810T113642Z-ceb8e4` đạt Page Hit@K
78,21%. Hai run 50 câu có generation cho thấy dense 24%/Page Hit 72,34%, còn dense+reranker
22%/68,09%; vì vậy reranker hiện không phải default tốt hơn. Chart/figure không được đưa vào điểm
kết luận text-only.

## 3. Các thay đổi đã triển khai

- `app/scifact.py`: downloader, kiểm tra ZIP, index 5.183 abstract theo batch, collection riêng,
  open-corpus retrieval và bộ metric BEIR.
- `app/rgb.py`: tải ba JSONL tiếng Anh, dựng controlled context có seed, bốn track, scorer official-style,
  JSON/CSV và cancel.
- `app/llm.py`: prompt/stream RGB riêng, deterministic, thinking OFF và abortable.
- `app/task_coordinator.py`: benchmark retrieval tuân theo `RAG_RETRIEVAL_DEVICE=cpu`; Ollama giữ GPU.
- `app/qasper.py`: preset `text` loại unanswerable khỏi primary population.
- `app/vector_store.py`: count/delete theo benchmark user namespace an toàn.
- `app/main.py`, Java `BenchmarkController`, FE `/admin/retrieval-eval`: route/UI/report cho bốn suite.
- Test cuối: 52 pytest + 4 subtest; TypeScript `tsc --noEmit`; Gradle test đều thành công.

Collection nghiệp vụ `dqas_text_chunks` không bị xóa/rebuild. SciFact dùng
`benchmark_beir_scifact`; QASPER/MMLongBench giữ benchmark user namespace; RGB không tạo vector.

## 4. Cách báo cáo trong luận văn

Nên trình bày ba tầng độc lập:

1. **Retriever quality:** BEIR SciFact nDCG@10 = 0,6437 và Recall@100 = 0,9037.
2. **End-to-end document QA:** QASPER Text-only Answerable F1; tạm thời 0,4962/200 câu, oracle
   0,6449; điểm chính thức cần run đủ 759 câu.
3. **Robustness:** RGB bốn track riêng; nhấn mạnh counterfactual 0,60 là hạn chế.

MMLongBench chỉ dùng để mô tả stress test PDF dài/layout. Không lấy Page Hit 99,74% của QASPER để
gọi là “chatbot chính xác 99,74%”: đó là retrieval evidence hit, không phải Answer-F1.

## 5. Hướng cải thiện có căn cứ

1. Chạy QASPER 759 câu với generation qua đêm để chốt Answer-F1 và khoảng tin cậy; không tiếp tục
   tối ưu trên các mẫu 50 câu.
2. Thêm BM25 cho **SciFact benchmark collection trước**, fusion với dense bằng RRF và giữ chỉ khi
   nDCG@10 vượt 0,665 cùng latency chấp nhận được. Kết quả SciFact hiện là căn cứ mạnh hơn phỏng đoán.
3. Ưu tiên evidence selector/answer constraints cho QASPER vì retrieval recall đã bão hòa; không tăng
   Top-K mù quáng vì prompt-visible evidence vẫn mất 6,02% do truncation/nhiễu.
4. Counterfactual RGB không phải mục tiêu sản phẩm chính. Nếu cải thiện, cần checker riêng hoặc model
   có kiến thức mạnh hơn; không nên làm prompt dài hơn cho toàn bộ chatbot.
5. Chưa triển khai visual retrieval. Cách phân tầng benchmark hiện phù hợp với định hướng trong
   pdfQA, DuReader_vis, Scaling Beyond Context và HiSciBench: tách retrieval, QA, robustness và
   modality thay vì gộp mọi năng lực vào một con số.

## 6. Nguồn trích dẫn

### Nguồn benchmark/mô hình chính

1. P. Dasigi et al., “A Dataset of Information-Seeking Questions and Answers Anchored in Research
   Papers,” NAACL 2021, arXiv:2105.03011. https://arxiv.org/abs/2105.03011
2. N. Thakur et al., “BEIR: A Heterogenous Benchmark for Zero-shot Evaluation of Information
   Retrieval Models,” NeurIPS 2021 Datasets and Benchmarks, arXiv:2104.08663.
   https://arxiv.org/abs/2104.08663
3. J. Chen et al., “Benchmarking Large Language Models in Retrieval-Augmented Generation,” AAAI
   2024, arXiv:2309.01431. https://arxiv.org/abs/2309.01431
4. J. Chen et al., “M3-Embedding: Multi-Linguality, Multi-Functionality, Multi-Granularity Text
   Embeddings Through Self-Knowledge Distillation,” arXiv:2402.03216.
   https://arxiv.org/abs/2402.03216
5. Official implementations/datasets: https://github.com/beir-cellar/beir and
   https://github.com/chen700564/RGB

### Paper đã có trong thư mục luận văn dùng để biện minh thiết kế đánh giá

- Tobias Schimanski et al., “pdfQA: Diverse, Challenging, and Realistic Question Answering over
  PDFs,” arXiv:2601.02285. `paper/04-pdfqa/original.pdf`.
- Le Qi et al., “DuReader_vis: A Chinese Dataset for Open-domain Document Visual Question
  Answering,” Findings of ACL 2022. `paper/10-dureader-vis/original.pdf`.
- Sensen Gao et al., “Scaling Beyond Context: A Survey of Multimodal Retrieval-Augmented Generation
  for Document Understanding,” arXiv:2510.15253. `paper/12-scaling-beyond-context-survey/original.pdf`.
- Lukasz Borchmann et al., “Strategic Navigation or Stochastic Search? How Agents and Humans Reason
  Over Document Collections,” arXiv:2603.12180. `paper/24-madqa-strategic-navigation/original.pdf`.
- Yaping Zhang et al., “HiSciBench: A Hierarchical Multi-disciplinary Benchmark for Scientific
  Intelligence from Reading to Discovery,” arXiv:2512.22899.
  `paper/30-hiscibench/original.pdf`.
