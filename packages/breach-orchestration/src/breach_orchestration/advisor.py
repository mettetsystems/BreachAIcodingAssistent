from __future__ import annotations

import json

from breach_models import ChatMessage, ModelClient, ModelClientError, ModelRequest
from breach_orchestration.ports import OrchestratorAdvice, OrchestratorSnapshot


class LocalOrchestratorAdvisor:
    """Asks the ORCHESTRATOR role for a ready-set preference. Parse failures fall back."""

    def __init__(self, client: ModelClient) -> None:
        self._client = client

    async def advise(self, snapshot: OrchestratorSnapshot) -> OrchestratorAdvice:
        ready = list(snapshot.ready_task_ids)
        try:
            response = await self._client.generate(
                ModelRequest(
                    messages=[
                        ChatMessage(
                            role="system",
                            content=(
                                "You advise a deterministic orchestrator. "
                                "Reply with JSON only: "
                                '{"recommended_task_ids":["id"]} using a subset of ready ids.'
                            ),
                        ),
                        ChatMessage(
                            role="user",
                            content=json.dumps(
                                {
                                    "job_id": snapshot.job_id,
                                    "ready_task_ids": ready,
                                    "blocked_task_ids": snapshot.blocked_task_ids,
                                }
                            ),
                        ),
                    ]
                )
            )
            parsed = _parse_ids(response.text, ready)
            return OrchestratorAdvice(
                recommended_task_ids=parsed or ready,
                notes=response.text[:500],
            )
        except (ModelClientError, json.JSONDecodeError, ValueError, TypeError):
            return OrchestratorAdvice(recommended_task_ids=ready, notes="advisor fallback")


def _parse_ids(text: str, ready: list[str]) -> list[str]:
    data = json.loads(text)
    if not isinstance(data, dict):
        return []
    raw = data.get("recommended_task_ids", [])
    if not isinstance(raw, list):
        return []
    allowed = set(ready)
    return [item for item in raw if isinstance(item, str) and item in allowed]
