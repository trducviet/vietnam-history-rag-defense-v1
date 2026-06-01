# Final Release Demo Runbook

## Startup

```powershell
cd vietnam-history-chatbot
Copy-Item .env.example .env
npm ci
npm run rag:service
```

In a second terminal:

```powershell
cd vietnam-history-chatbot
npm run dev
```

Open `http://localhost:3000/`.

## Checks

```text
GET http://127.0.0.1:31114/health
GET http://127.0.0.1:31114/ready
GET http://localhost:3000/api/web-demo-health
```

Expected release state:

- `release_profile_only = true`
- default data profile is `stage20g2_candidate`
- local queries report zero cloud calls
- cloud mode is shown only when 9Router is configured locally

## Demonstration Boundary

- Use `Tra cuu` to demonstrate local/no-cloud RAG.
- Use `Dien giai AI` only as optional cloud-backed generation.
- Do not call `/api/demo-chat` or `/api/chat`.
- Do not include `.env` in a ZIP or submission folder.
