# switchyard adapter

HTTP adapter for hybrid planning. Does not import NVIDIA or Switchyard SDKs.

Expected service (translator can sit in front of real Switchyard later):

- `GET /health`
- `POST /v1/classify` → `{ "route": "local" | "foundation", "reason": "..." }`
- `POST /v1/plan` → `{ "plan": {ExecutionPlan} }`

Request bodies include title, objective, and coding_prompt_spec only — not private source files.
