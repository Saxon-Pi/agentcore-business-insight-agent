from datetime import datetime, timezone
from uuid import uuid4

from app.models import SessionCreate, SessionResponse


class SessionRepository:
    def __init__(self) -> None:
        # key: session_id (str), value: SessionResponse オブジェクト
        self._sessions: dict[str, SessionResponse] = {}

    # Session を作成
    def create(self, request: SessionCreate) -> SessionResponse:
        now = datetime.now(timezone.utc)
        session_id = str(uuid4())

        session = SessionResponse(
            session_id=session_id,
            title=request.title,
            description=request.description,
            created_at=now,
            updated_at=now,
        )

        self._sessions[session_id] = session

        return session
    
    # 全 Session を取得
    def list(self) -> list[SessionResponse]:
        return list(self._sessions.values())
    
    # 特定の Session ID の Session を取得
    def get(self, session_id: str) -> SessionResponse | None:
        return self._sessions.get(session_id)
