# CLEAN SUBMISSION PLAN

> **Audit Date:** 2026-05-17T03:36+07:00 | **Mode:** READ-ONLY

---

## 1. Rewrite hay Giữ?

### Đánh giá: **KHÔNG rewrite toàn bộ. Giữ project hiện tại, clean up và bổ sung.**

**Lý do:**
- Project đã có architecture hoàn chỉnh: routing → retrieval → reranking → evidence → context → generation → verification
- 77 check/verify scripts + 226 reports chứng minh quá trình phát triển phong phú
- Dual-index (event + synthesis), hybrid retrieval (BM25 + vector), RRF fusion đều hoạt động
- Benchmark pipeline có sẵn (48 QA, 48 retrieval, 98 hard negatives)
- Web demo UI có sẵn

**Rủi ro nếu rewrite:**
- Mất toàn bộ patch history (9A–10C)
- Mất embedding caches (~64MB, đã tốn API cost)
- Mất 226 reports chứng minh quá trình eval

---

## 2. Phần Nên Giữ

| Component | Giữ | Lý do |
|-----------|-----|-------|
| `src/` core modules | ✅ | Architecture hoàn chỉnh |
| `corpus/runtime/` | ✅ | Source of truth |
| `corpus/events.jsonl` | ✅ | Rich enrichment source |
| `corpus/sources.jsonl` | ✅ | Citation provenance |
| `evaluation/*.jsonl` | ✅ | Benchmark files |
| `cache/*_10b.json` | ✅ | Pre-built embeddings |
| `demo/` | ✅ | Demo question sets |
| `public/` | ✅ | Web UI |
| Reports quan trọng | ✅ | Chọn lọc |

---

## 3. Phần Nên Tách/Làm Sạch

| Item | Action | Lý do |
|------|--------|-------|
| 77 scripts | Tách thành `scripts/core/` vs `scripts/legacy/` | Quá nhiều, khó tìm |
| 226 reports | Giữ top 10-15 quan trọng, archive phần còn lại | Quá nhiều cho demo |
| `blind_generalization_*` | Move to `evaluation/` | Không nên ở root |
| `capability_boundary_*` | Move to `evaluation/` | Không nên ở root |
| `debug_paris.ts` | Delete hoặc move | Dev artifact |
| `verify.bat` | Archive | Dev artifact |

---

## 4. Cấu Trúc Clean Data Pack Đề Xuất

```
data_packs/
├── DATA_PACK_1930_1945/
│   ├── manifest.json
│   ├── sources/sources.jsonl
│   ├── candidates/
│   │   ├── events_candidate.jsonl
│   │   └── synthesis_candidate.jsonl
│   ├── staging/
│   │   ├── events_staging.jsonl
│   │   └── synthesis_staging.jsonl
│   ├── evaluation/
│   │   └── qa_benchmark_1930_1945.jsonl
│   └── reports/
│       └── integration_report.md
├── DATA_PACK_1945_1954/   (future)
└── DATA_PACK_1954_1975/   (future)
```

---

## 5. Cấu Trúc Report Nộp Đồ Án

```
submission/
├── README.md                        ← Tổng quan project
├── chapters/
│   ├── ch1_introduction.md          ← Giới thiệu đề tài
│   ├── ch2_background.md            ← Cơ sở lý thuyết (RAG, BM25, embeddings)
│   ├── ch3_architecture.md          ← Kiến trúc hệ thống
│   ├── ch4_implementation.md        ← Chi tiết triển khai
│   └── ch5_evaluation.md            ← Đánh giá và kết quả
├── figures/
│   ├── architecture_diagram.png
│   ├── retrieval_pipeline.png
│   └── benchmark_results.png
├── appendix/
│   ├── CORPUS_SCHEMA_AUDIT.md
│   ├── RETRIEVAL_PIPELINE_AUDIT.md
│   └── BENCHMARK_EVAL_AUDIT.md
└── demo/
    ├── demo_script.md               ← Kịch bản demo
    └── screenshots/
```

---

## 6. Flow Demo Cho Giáo Viên

```
1. Source Collection
   "Chúng em thu thập dữ liệu từ Encyclopaedia Britannica, Bảo tàng LSQG,
    Bộ Ngoại giao VN — 104 nguồn, 434 sự kiện, 100 tài liệu tổng hợp"

2. Data Processing
   "Dữ liệu được chuẩn hóa thành schema thống nhất với ID, title, summary,
    text_for_embedding, source_ids, verification_status"

3. Indexing
   "Xây dựng dual index: Event (427 docs) + Synthesis (101 docs)
    BM25 lexical index + Vector embeddings (text-embedding-3-large)"

4. Retrieval
   "Hybrid retrieval: BM25 + Vector → RRF fusion → Reranking → Evidence selection"

5. Answer Generation
   "Context bundle → GPT-5.4 → Answer verification → Citation enrichment"

6. Evaluation
   "48 câu QA benchmark, 48 retrieval queries, 98 hard negatives,
    115 blind generalization questions"

7. Demo
   [Chạy web UI, hỏi 9 câu primary demo, show citations + confidence]
```

---

## 7. Lộ Trình 7 Ngày

### Ngày 1: Data Pack Infrastructure
- [ ] Tạo `data_packs/DATA_PACK_1930_1945/` directory structure
- [ ] Tạo manifest.json template
- [ ] Tạo `scripts/transform-data-pack.ts` skeleton
- [ ] Viết dedup checker

### Ngày 2: Data Preparation
- [ ] Chuẩn bị candidate events cho 1930–1945
- [ ] Chuẩn bị candidate synthesis (period_overview, timeline, profiles)
- [ ] Chuẩn bị sources mới
- [ ] Chạy dedup check với data hiện tại

### Ngày 3: Data Transform & Staging
- [ ] Transform candidates → staging (schema mapping)
- [ ] Generate text_for_embedding blocks
- [ ] Assign IDs (EVT, SYN, SRC)
- [ ] Validate staging data

### Ngày 4: Eval & Merge
- [ ] Chạy retrieval eval trên staging + existing
- [ ] Kiểm tra benchmark regression
- [ ] Merge staging → runtime
- [ ] Rebuild BM25 indexes
- [ ] (Optional) Regenerate embeddings nếu có budget API

### Ngày 5: Benchmark & QA
- [ ] Tạo qa_benchmark_1930_1945.jsonl (10–15 câu)
- [ ] Chạy full benchmark suite
- [ ] Fix issues nếu có
- [ ] Update demo questions

### Ngày 6: Report & Documentation
- [ ] Clean up reports/ (archive old, keep important)
- [ ] Viết submission chapters outline
- [ ] Chuẩn bị demo script
- [ ] Screenshot/record demo

### Ngày 7: Final Polish & Rehearsal
- [ ] Review toàn bộ
- [ ] Rehearse demo flow
- [ ] Final regression test
- [ ] Package submission

---

## 8. Những Gì KHÔNG Nên Làm Nữa

1. **KHÔNG rewrite architecture** — Project đã ổn định
2. **KHÔNG thêm framework mới** (React, Next.js, etc.) — Web demo đủ dùng
3. **KHÔNG optimize performance** — In-memory BM25 + vector đủ cho demo scale
4. **KHÔNG thêm features phức tạp** — Multi-turn conversation, user history, etc.
5. **KHÔNG tạo training data** — Đây là RAG, không phải fine-tuning project
6. **KHÔNG đổi embedding model** — Sẽ phải regenerate toàn bộ cache
7. **KHÔNG refactor types.ts** — 598 lines nhưng ổn định, có TypeScript checking

---

## 9. Cách Giải Thích Data Coverage Với Giáo Viên

### Key Messages:

1. **"Hệ thống cover giai đoạn 1858–2000 với 427 events và 101 synthesis docs"**
   - Không claim 100% coverage
   - Nói rõ đây là curated dataset, không phải scraping toàn bộ

2. **"Có 104 nguồn citations từ Encyclopaedia Britannica, Bảo tàng LSQG, Bộ Ngoại giao VN"**
   - Nhấn mạnh nguồn uy tín
   - 18% verified, 22% reviewed, 60% unverified nhưng có structured data

3. **"Hệ thống xử lý trung thực khi thiếu dữ liệu"**
   - OOS detection cho câu hỏi ngoài phạm vi
   - Confidence level (high/medium/low) cho câu trả lời
   - Corpus gap handling khi không đủ evidence

4. **"Data pack approach cho phép mở rộng incremental"**
   - DATA_PACK_1930_1945 làm mẫu
   - Có thể mở rộng sang 1945–1954, 1954–1975
   - Staging → eval → merge flow đảm bảo chất lượng

5. **"Benchmark pipeline chứng minh quality"**
   - 48 QA questions with gold answers
   - 115 blind generalization questions
   - Hard negative testing
   - Retrieval precision/recall metrics
