# Final Defense Metrics One Page

## Promoted Runtime

| Item | Value |
|---|---|
| Promotion stage | `STAGE20G5` |
| Default profile | `stage20g2_candidate` |
| Local endpoint | `POST /api/local-hybrid-chat` |
| Optional API endpoint | `POST /api/9router-fast-chat` |
| Health endpoint | `GET /api/web-demo-health` |

## Stage20G5 Gate Results

| Metric | Local no-cloud | API-fast/cloud |
|---|---:|---:|
| Cases run | 79 | 32 |
| Average score on executed gate | 10.0 | 10.0 |
| Minimum score on executed gate | 10.0 | 10.0 |
| Issue count | 0 | 0 |
| Average latency | 135.1 ms | 4391.7 ms |
| P95 latency | 235.8 ms | 6656.3 ms |
| Cloud API/LLM calls | 0 / 0 | 32 / 32 |
| Cloud embedding calls | 0 | 0 |

## Stage21 Screenshot QA

| Metric | Value |
|---|---:|
| Local endpoint captures | 4 |
| Screenshots | 5 |
| Runtime errors | 0 |
| Average request wall latency in screenshot QA | 124.2 ms |
| Cloud API/LLM/embedding calls in capture | 0 / 0 / 0 |
| Visible stale Stage15G label | false |
| Visible stale `~22.9s` latency | false |

## Interpretation Boundary

Metrics represent executed QA gates and screenshots. They support a controlled academic demonstration under tested conditions; they do not prove all possible questions are correct or that the system is production-ready.
