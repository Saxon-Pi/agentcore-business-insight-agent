from datetime import datetime, timezone
from uuid import uuid4

from app.models import (
    SessionCreate,
    SessionListResponse,
    SessionReplace,
    SessionResponse,
    SessionUpdate,
)


class SessionRepository:
    def __init__(self) -> None:
        # key: session_id (str), value: SessionResponse オブジェクト
        self._sessions: dict[str, SessionResponse] = {}

    def create(self, request: SessionCreate) -> SessionResponse:
        """Session を作成"""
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
    
    def list(self) -> list[SessionResponse]:
        """全 Session を取得"""
        return list(self._sessions.values())
    
    def get(self, session_id: str) -> SessionResponse | None:
        """特定の Session ID の Session を取得"""
        return self._sessions.get(session_id)
    
    def replace(
        self,
        session_id: str,
        request: SessionReplace,
    ) -> SessionResponse | None:
        """特定の Session ID の Session の内容 (title/description) を置換"""
        current_session = self._sessions.get(session_id)

        if current_session is None:
            return None

        replaced_session = SessionResponse(
            session_id=current_session.session_id,
            title=request.title,
            description=request.description,
            created_at=current_session.created_at,
            updated_at=datetime.now(timezone.utc),
        )

        self._sessions[session_id] = replaced_session

        return replaced_session

    def update(
        self,
        session_id: str,
        request: SessionUpdate,
    ) -> SessionResponse | None:
        """特定の Session ID の Session の内容 (title/descriptionのいずれか) を更新"""
        current_session = self._sessions.get(session_id)

        if current_session is None:
            return None

        updated_session = SessionResponse(
            session_id=current_session.session_id,
            title=(
                request.title
                if request.title is not None
                else current_session.title
            ),
            description=(
                request.description
                if request.description is not None
                else current_session.description
            ),
            created_at=current_session.created_at,
            updated_at=datetime.now(timezone.utc),
        )

        self._sessions[session_id] = updated_session

        return updated_session

    def delete(self, session_id: str) -> bool:
        """特定の Session ID の Session を削除"""
        if session_id not in self._sessions:
            return False

        del self._sessions[session_id]

        return True
