# Đánh giá QASPER cross-page: baseline và paragraph/section index v2

Ngày chạy: 2026-08-14  
Dataset: QASPER validation, revision `fdc9d8214fbab5dd782958601db4d678e6934a54`  
Generator: `qwen3.5:9b` qua Ollama cục bộ, thinking OFF  
Retriever: BGE-M3 + BM25 + RRF, single gold document, không dùng BGE reranker

## 1. Thiết kế phép thử

- Tập text-answerable có 759 câu; trong đó 139 câu được coi là **reliable cross-page**: mọi annotation có evidence hợp lệ đều cần hơn một trang.
- Chọn cố định 100/139 câu bằng random seed 42. Cohort này nằm trong 76 paper.
- `fixedCohort=true` buộc baseline và v2 chạy đúng cùng sample; benchmark báo lỗi nếu thiếu paper thay vì tự đổi mẫu.
- Baseline giữ nguyên index cũ. V2 dùng user/index logic riêng `benchmark:qasper:v2`, không ghi đè baseline.
- Exact evidence hit là tỷ lệ có ít nhất một gold evidence paragraph xuất hiện nguyên vẹn trong retrieved contexts.
- Prompt evidence recall đo token evidence còn nhìn thấy sau bước dựng prompt.
- Answer-F1 là QASPER token F1 lớn nhất trên các human answer annotations; citation không nằm trong chuỗi chấm.

## 2. Index v2 đã triển khai

- Paragraph parent và child window tối đa 220 từ, overlap 40 từ.
- `headingPath` được tách theo hierarchy `:::` của QASPER.
- Lưu `sectionNumber`, `sectionTitle`, `sectionKey`, `sectionChunkIndex` và toàn bộ `pageNumbers` mà paragraph trải qua.
- Section coverage audit đạt 100% trên cohort: 3.809 child windows và 3.741 paragraph parents.
- Production ingestion nhận `sectionState` từ BE và trả lại state của batch trước cho batch sau, nên heading không còn reset sau mỗi 10 trang.
- Bounded neighbor graph chỉ xét parent liền trước/liền sau khác trang và chỉ được kích hoạt khi query được nhận diện multi-evidence; số neighbor bị chặn trong khoảng 0–4.

## 3. Kết quả cross-page retrieval-only, 100 câu

| Biến thể | Run ID | Exact evidence hit | Prompt evidence recall | Page recall | MRR | Retrieval latency |
|---|---|---:|---:|---:|---:|---:|
| Baseline, top-15/final-8 | `20260814T032922Z-ee8063` | 63,00% | 93,34% | 98,50% | 70,78% | 69,7 ms |
| V2, top-15/parent-8, graph OFF | `20260814T032952Z-671232` | 78,00% | 91,53% | 86,83% | 67,66% | 71,0 ms |
| V2, top-20/parent-10, graph ON | `20260814T033120Z-6ac51c` | **85,00%** | **94,56%** | 91,83% | 66,97% | **70,6 ms** |
| V2, top-20/parent-10, graph OFF | `20260814T035342Z-d3bb99` | **85,00%** | **94,56%** | 91,83% | 66,97% | 71,3 ms |

Top-20/parent-10 là thay đổi quan trọng; graph không làm tăng exact hit, prompt recall, page recall hoặc MRR ở cấu hình này. Graph ON kích hoạt 36% câu nhưng trung bình chỉ thêm 0,31 parent/câu.

## 4. Kết quả Answer-F1 cross-page, 100 câu

| Biến thể | Run ID | Answer-F1 | Exact hit | Prompt recall | Tổng latency/câu |
|---|---|---:|---:|---:|---:|
| Baseline | `20260814T033455Z-171c7b` | **40,94%** | 63,00% | 93,34% | 5.979,4 ms |
| V2 + graph | `20260814T034508Z-7eb295` | 38,97% | **85,00%** | **94,56%** | 4.579,9 ms |
| V2 graph OFF | `20260814T035406Z-f8222b` | 38,77% | **85,00%** | **94,56%** | **4.552,2 ms** |

V2 vượt mốc quyết định 37,73% nhưng thấp hơn baseline 2,17 điểm F1 ở cấu hình graph OFF. Đối chiếu từng câu cho thấy v2 tăng đáng kể ở 15 câu, giảm ở 24 câu và gần như giữ nguyên ở 61 câu. Nguyên nhân còn lại nằm ở thứ hạng/độ phủ evidence và cách generator chuyển evidence thành list hoặc span chính xác; việc tìm được một gold paragraph không đảm bảo đã lấy đủ mọi item của câu hỏi multi-evidence.

## 5. Kiểm tra single-page trên cùng 76 paper

| Biến thể | Run ID | Exact hit | Prompt recall | Page recall | Retrieval latency |
|---|---|---:|---:|---:|---:|
| Baseline, 100 câu | `20260814T033323Z-8b3087` | 82,00% | 95,11% | 99,00% | 72,1 ms |
| V2 top-20/parent-10 + graph, 100 câu | `20260814T033348Z-b0fbda` | **85,00%** | 93,26% | 98,00% | **71,8 ms** |

Exact hit tăng 3 điểm và latency không tăng. Prompt recall giảm 1,85 điểm và page recall giảm 1 điểm; đây là trade-off nhỏ nhưng phải báo cáo, không nên mô tả v2 là thắng mọi metric.

## 6. Đối chiếu gate và quyết định

| Gate đã định trước | Kết quả v2 | Kết luận |
|---|---:|---|
| Exact evidence hit > 61,87% | 85,00% | Đạt |
| Answer-F1 cross-page > 37,73% | 38,97% (graph ON) | Đạt |
| Prompt evidence recall không giảm | 94,56% so với 93,34% | Đạt |
| Retrieval latency không tăng quá 30% | +1,3% ở run tốt nhất | Đạt |
| Single-page không giảm đáng kể | exact +3 điểm; prompt -1,85 điểm | Đạt, có trade-off |

Quyết định:

1. **Giữ v2 như một experimental benchmark/index riêng** vì vượt toàn bộ gate và cho retrieval exact paragraph tốt hơn rõ rệt.
2. **Không thay baseline chatbot mặc định ở thời điểm này** vì baseline Answer-F1 vẫn cao hơn khoảng 2 điểm.
3. **Graph để OFF mặc định**, chỉ giữ công tắc ablation. Nó chưa bổ sung gold evidence ở top-10 và lợi ích F1 0,2 điểm là không đủ tin cậy.
4. Preset v2 được chốt ở hybrid RRF, candidate top-20, parent top-10, fixed cohort, thinking OFF.

## 7. Cơ sở từ các paper nội bộ

- MoDora đề xuất hierarchical component tree và question-type-aware retrieval; v2 hiện thực hóa phần nhẹ bằng paragraph parent, child windows và heading ancestry, chưa tuyên bố đã có CCTree đầy đủ: [P03 summary](../paper/03-modora/tom-tat.md), [P03 PDF](../paper/03-modora/original.pdf).
- DMAP phê bình flat chunk và dùng structural document map; section metadata/coverage audit của v2 là bước cấu trúc hóa có kiểm soát, chưa có reflective sufficiency loop: [P14 summary](../paper/14-dmap/tom-tat.md), [P14 PDF](../paper/14-dmap/original.pdf).
- LAD-RAG dùng neural index song song symbolic layout graph và dynamic retrieval. Bounded neighbor graph của v2 chỉ là phép thử tối giản; ablation cho thấy chưa nên nâng nó thành graph RAG mặc định: [P21 summary](../paper/21-lad-rag/tom-tat.md), [P21 PDF](../paper/21-lad-rag/original.pdf).
- Survey Scaling Beyond Context nhấn mạnh trade-off hiệu quả, granularity và graph/agent architecture; phép thử này tuân theo tinh thần đó bằng cách đặt gate latency và chỉ giữ thành phần có bằng chứng thực nghiệm: [P12 summary](../paper/12-scaling-beyond-context-survey/tom-tat.md), [P12 PDF](../paper/12-scaling-beyond-context-survey/original.pdf).

Không nên viết trong luận văn rằng hệ thống đã triển khai full document graph. Mô tả chính xác là: **paragraph/section hierarchical index với bounded adjacent-parent expansion thử nghiệm**.
