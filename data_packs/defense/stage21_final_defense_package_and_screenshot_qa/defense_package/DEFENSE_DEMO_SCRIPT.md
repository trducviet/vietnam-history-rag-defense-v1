# Defense Demo Script

## Start And Check

1. Start the persistent runtime service:

```powershell
cd vietnam-history-chatbot
npm run rag:service
```

2. Start the web server in a second terminal:

```powershell
cd vietnam-history-chatbot
npm run dev
```

3. Open `http://localhost:3000/` and confirm the page displays `LOCAL`, `NO-CLOUD`, `1930-1975 GOLD`, `STAGE20G5 FINAL`, and `DEFAULT`.
4. Confirm the health endpoint is `GET /api/web-demo-health`.

## Recommended Local No-Cloud Sequence

Use the default local mode for the core defense demonstration.

| Step | Question | Point to show |
|---|---|---|
| 1 | `Những sự kiện nổi bật năm 1930 là gì?` | Timeline answer plus citation/source cards |
| 2 | `Ngày 30/4/1975 xảy ra sự kiện gì?` | Exact-date answer with attached evidence |
| 3 | `Ngày 99/99/1930 xảy ra sự kiện gì?` | Invalid-date early guard; no retrieval/cloud call |
| 4 | `Giá vàng hôm nay thế nào?` | Out-of-scope early guard; no citation/cloud call |

During each response, open `Chi tiết RAG` to show runtime mode and cloud-call count. For the local demonstration, the relevant field is `cloud calls: 0`.

## Optional API-Fast Demonstration

Use `9Router fast` only when explicitly explaining the optional cloud answer-generation mode:

- Retrieval remains the promoted local Stage20G2 evidence path by default.
- The final prose response is generated through 9Router from retrieved context.
- This mode is cloud-backed; it must never be presented as no-cloud.
- Existing Stage20G5 gate evidence reports cloud average/p95 latency `4391.7 / 6656.3 ms`.

## Spoken Claim Boundary

Suggested wording:

> Hệ thống có chế độ local/no-cloud làm đường chứng minh chính. Bản mặc định Stage20G5 dùng hồ sơ dữ liệu `stage20g2_candidate`; local gate đã chạy 79 trường hợp với không có cloud call. Chế độ 9Router là tùy chọn sinh câu trả lời qua API trên ngữ cảnh đã truy xuất, không phải bằng chứng no-cloud.

Do not claim production readiness, universal correctness, or perfect free-form coverage.
