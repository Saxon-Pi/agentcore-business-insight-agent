"""
AI Business Insight Agent の FastAPI エントリーポイント
本アプリケーションは、AI Agent と連携するための REST API を提供する

主な役割:
- REST API エンドポイントの公開
- Pydantic による Request / Response の検証
- Session Repository を利用したセッションメタデータ管理
- AgentCore Runtime との連携
- Session ID を利用した継続会話の実現

現在のエンドポイント:
- GET    /greeting
    動作確認用 API

- POST   /sessions
    Session を新規作成する

- GET    /sessions
    Session 一覧を取得する

- GET    /sessions/{session_id}
    Session を取得する

- PUT    /sessions/{session_id}
    Session を全置換する

- PATCH  /sessions/{session_id}
    Session を部分更新する

- DELETE /sessions/{session_id}
    Session を削除する

- POST   /sessions/{session_id}/messages
    AgentCore Runtime と連携し、
    Session を利用した継続会話を行う
"""

from fastapi import FastAPI, Response, status, HTTPException

from app.config import (
    AGENTCORE_RUNTIME_ARN,
    AWS_REGION,
)

from app.agentcore_client import (
    AgentCoreClient,
    AgentCoreInvocationError,
)

from app.repository import SessionRepository

from app.models import (
    MessageCreate,
    MessageResponse,
    SessionCreate,
    SessionListResponse,
    SessionReplace,
    SessionResponse,
    SessionUpdate,
)


repository = SessionRepository()

agentcore_client = AgentCoreClient(
    runtime_arn=AGENTCORE_RUNTIME_ARN,
    region_name=AWS_REGION,
)

# /docs を自動生成
app = FastAPI(
    title="AI Business Insight Agent API",
    version="0.1.0",
)

# API の疎通確認用メッセージを取得する
@app.get("/greeting")
def greeting() -> dict[str, str]:
    return {"message": "Hello!"}

# Session を新規作成する
@app.post(
    "/sessions",
    # この API の Responseを SessionResponse の形として扱う
    response_model=SessionResponse,
    # 正常時に返す HTTP Status Code
    status_code=status.HTTP_201_CREATED,
)
def create_session(
    # クライアントから送られた Request Body を型に合わせて取得
    request: SessionCreate,
    # FastAPI が最終的に返す HTTP Response そのものを操作するための引数
    response: Response,
) -> SessionResponse:
    session = repository.create(request)

    # Header に ocation: /sessions/abc123 を追加
    # （Location Header に作成したリソースの URI を設定）
    response.headers["Location"] = f"/sessions/{session.session_id}"

    return session

# Session 一覧を取得する
@app.get(
    "/sessions",
    response_model=SessionListResponse,
    status_code=status.HTTP_200_OK,
)
def list_sessions() -> SessionListResponse:
    sessions = repository.list()

    return SessionListResponse(
        items=sessions,
        count=len(sessions),
    )

# 特定の Session ID の Session を取得する
@app.get(
    "/sessions/{session_id}",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
)
def get_session(session_id: str) -> SessionResponse:
    session = repository.get(session_id)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    return session

# 特定の Session ID の Session の内容 (title/description) を置換する
@app.put(
    "/sessions/{session_id}",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
)
def replace_session(
    session_id: str,
    request: SessionReplace,
) -> SessionResponse:
    session = repository.replace(
        session_id=session_id,
        request=request,
    )

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    return session

# 特定の Session ID の Session の内容 (title/descriptionのいずれか) を更新する
@app.patch(
    "/sessions/{session_id}",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
)
def update_session(
    session_id: str,
    request: SessionUpdate,
) -> SessionResponse:
    # リクエストの Body が空白の場合は更新しない
    if request.title is None and request.description is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided",
        )

    session = repository.update(
        session_id=session_id,
        request=request,
    )

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    return session

# 特定の Session ID の Session を削除する
@app.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_session(session_id: str) -> None:
    deleted = repository.delete(session_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

# 特定の Session に Message を追加し、AI Agent の回答を取得する
@app.post(
    "/sessions/{session_id}/messages",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def create_message(
    session_id: str,
    request: MessageCreate,
) -> MessageResponse:
    # FastAPI が管理する Session の存在確認
    session = repository.get(session_id)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    try:
        answer = agentcore_client.invoke(
            session_id=session_id,
            message=request.message,
        )
    except AgentCoreInvocationError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AgentCore Runtime invocation failed",
        ) from error

    return MessageResponse(
        session_id=session_id,
        message=request.message,
        answer=answer,
    )
