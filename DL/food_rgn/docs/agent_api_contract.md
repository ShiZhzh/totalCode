# Agent API Contract (L2)

## Scope
This contract defines only new APIs under `/api/agent/*`.
Legacy route contracts are intentionally unchanged.

## Endpoints

### `POST /api/agent/chat`
Required:
- `message: string`
- auth: `Authorization: Bearer <token>` OR `userId`

Optional:
- `sessionId: string`

Response fields:
- `success: bool`
- `sessionId: string`
- `traceId: string`
- `scene: "chat"`
- `answer: string`
- `riskLevel: "low" | "medium" | "high"`
- `actionItems: array`
- `mealAdvice: array`
- `followUp: array`
- `sources: array`
- `toolsUsed: array`

### `POST /api/agent/advice/from-dish`
Required:
- `dishes: array` (or JSON array string)
- auth: Bearer OR `userId`

Optional:
- `mealType: string`
- `eventTime: datetime string`
- `sessionId: string`

Response:
- all base fields from `/chat`
- `hitAllergens: array`
- `relatedEventId: number | null`

### `POST /api/agent/advice/from-menu`
Required:
- one of `ocrText` or `menuItems`
- auth: Bearer OR `userId`

Optional:
- `mealType: string`
- `sessionId: string`

Response:
- all base fields from `/chat`
- `parsedItems: array`

## Error Format
HTTP 400/500 use:
- `success: false`
- `error: string`

