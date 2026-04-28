# Food Health Backend + Agent (L2)

## Overview
This project is a Python + Flask + MySQL backend for diet and health management.

Legacy modules (user, intake, weight, goal, schedule, ai, yolo dish recognition) are kept unchanged in response shape.

Newly added L2 agent capabilities are exposed through **new APIs only** under `/api/agent/*`:
- `POST /api/agent/chat`
- `POST /api/agent/advice/from-dish`
- `POST /api/agent/advice/from-menu`

## Compatibility Promise
- Existing route URL/status/response fields are not changed.
- Old routes continue to work for existing frontend clients.
- New agent features are implemented in a new service layer and route layer.

## L2 Agent Architecture
1. Three-layer memory:
- Long-term feature memory: `agent_memory`
- Weekly memory (>=7 days): `user_health_daily_summary` + events/signals/intake/weight aggregate
- Daily detail memory: today's meal events, body signals, intake, schedules, recent chat snippets

2. Hybrid retrieval (MySQL only):
- Fulltext over `agent_knowledge_chunk`
- Keyword overlap reranking
- Top-K evidence for downstream reasoning

3. Multi-call LLM chain (4 calls):
- Planner -> Analyst -> Coach -> Reviewer
- Each step output is validated by strict schema
- Invalid schema triggers retry; final failure falls back to deterministic rule response

4. Observability:
- `agent_tool_calls`
- `agent_chat_log`
- `agent_recommendations`

5. Auto memory update:
- After each agent response, the system auto-extracts stable long-term traits.
- Primary strategy: LLM structured memory extraction (`memoryUpdates` schema).
- Fallback strategy: heuristic extraction from user query, answer, weekly risks, and scene signals.
- Writes back to `agent_memory` via upsert.

6. Menu normalization:
- OCR and raw menu items are merged and cleaned (price/noise removal).
- Safe synonym mapping is applied (e.g., `番茄炒蛋` -> `西红柿鸡蛋`, `宫保鸡丁` -> `宫爆鸡丁`).
- DB dish mapping enriches normalized items with calories and allergens.
- Keyword + DB allergen merge builds a consolidated allergen risk set.

## API Summary

### 1) POST `/api/agent/chat`
Request (JSON or form):
- `message` (required)
- `sessionId` (optional)
- `userId` (optional when Bearer token is provided)

Auth:
- Bearer token preferred
- `userId` fallback supported

Response:
- `success`, `sessionId`, `traceId`, `scene`, `answer`, `riskLevel`
- `actionItems`, `mealAdvice`, `followUp`
- `sources`, `toolsUsed`

### 2) POST `/api/agent/advice/from-dish`
Request:
- `dishes` (required array; JSON string accepted in form mode)
- `mealType` (optional)
- `eventTime` (optional `YYYY-MM-DD HH:MM:SS`)
- `sessionId` (optional)
- `userId` or Bearer

Response:
- same base fields as chat
- `hitAllergens`
- `relatedEventId`

### 3) POST `/api/agent/advice/from-menu`
Request:
- `ocrText` or `menuItems` (at least one)
- `mealType` (optional)
- `sessionId` (optional)
- `userId` or Bearer

Response:
- same base fields as chat
- `parsedItems`

## Tests
Run:

```bash
python -m unittest discover -s tests -p "test_*.py"
```

Included tests:
- Old route contract guardrails (missing-parameter behavior snapshots)
- Agent schema strict validation
- Orchestrator success/fallback behavior

## Notes
- No external vector database is required.
- Embedding/vector extension can be added later without breaking this architecture.
- Token optimization is intentionally not applied for this phase.
