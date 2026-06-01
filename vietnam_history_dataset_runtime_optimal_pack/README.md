# Vietnam History Runtime Optimal Pack

Đây là gói tài nguyên dataset tối ưu nhất để dùng ngay cho chatbot/RAG ở thời điểm hiện tại.

## Nên dùng file nào

- Dùng ngay cho 1 index hybrid duy nhất: `corpus/runtime/combined_runtime_hybrid.jsonl`
- Dùng tốt nhất cho chatbot chất lượng cao:
  - `corpus/runtime/events_indexable.jsonl` làm Event Index
  - `corpus/runtime/synthesis_indexable.jsonl` làm Synthesis Index

## Tài nguyên đi kèm
- `corpus/events.jsonl`: base corpus đầy đủ
- `corpus/sources.jsonl`: nguồn/provenance hiện có
- `corpus/synthesis/*.jsonl`: synthesis corpus
- `links/event_entity_links.jsonl`: liên kết event-entity
- `links/synthesis_event_links.jsonl`: liên kết synthesis-event
- `evaluation/*.jsonl`: benchmark retrieval hiện có

## Khuyến nghị triển khai
1. Build lexical + vector index cho events_indexable.jsonl
2. Build lexical + vector index cho synthesis_indexable.jsonl
3. Dùng hybrid retrieval + reranker
4. Với câu hỏi fact/date/actor: ưu tiên Event Index
5. Với câu hỏi explanation/comparison/timeline: ưu tiên Synthesis Index + Event Index
