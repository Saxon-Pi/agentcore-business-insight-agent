"""
AI Business Insight Agent の FastAPI エントリーポイント
本アプリケーションは、AI Agent と連携するための REST API を提供する

主な役割
- REST API エンドポイントの公開
- Pydantic による Request / Response の検証
- Session Repository を利用したセッションメタデータ管理
- AgentCore Runtime との連携（今後実装）

現在のエンドポイント
- GET  /greeting : 動作確認用 API
- POST /sessions : Session 作成 API（実装予定）
"""

from fastapi import FastAPI, Response, status

from app.models import SessionCreate, SessionResponse
from app.repository import SessionRepository

# /docs を自動生成
app = FastAPI(
    title="AI Business Insight Agent API",
    version="0.1.0",
)

repository = SessionRepository()

@app.get("/greeting")
def greeting() -> dict[str, str]:
    return {"message": "Hello!"}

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
