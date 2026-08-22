from breach_domain import CodingSession


class MemorySessionRepository:
    def __init__(self) -> None:
        self._sessions: dict[str, CodingSession] = {}

    async def get(self, session_id: str) -> CodingSession | None:
        session = self._sessions.get(session_id)
        return session.model_copy(deep=True) if session is not None else None

    async def save(self, session: CodingSession) -> None:
        self._sessions[session.session_id] = session.model_copy(deep=True)

    async def list_sessions(
        self, *, limit: int = 50, include_archived: bool = False
    ) -> list[CodingSession]:
        values = list(self._sessions.values())
        if not include_archived:
            values = [session for session in values if not session.archived]
        ordered = sorted(values, key=lambda session: session.updated_at, reverse=True)
        return [session.model_copy(deep=True) for session in ordered[:limit]]
