"""
Pydanticモデル
（主に Request / Response のデータ構造と型を定義・検証するために使う）
"""

from datetime import datetime

from pydantic import BaseModel, Field


class SessionCreate(BaseModel):
    """POST /sessions の Request Body"""
    title: str = Field(min_length=1, max_length=100)     # Session タイトル
    description: str = Field(default="", max_length=500) # Session 概要

class SessionResponse(BaseModel):
    """POST /sessions の Response Body"""
    session_id: str      # AgentCore Session ID
    title: str           # Session タイトル
    description: str     # Session 概要
    created_at: datetime # 作成日
    updated_at: datetime # 更新日

class SessionListResponse(BaseModel):
    """GET /sessions の Response Body"""
    items: list[SessionResponse] # 全 Session の一覧
    count: int                   # 件数

class SessionReplace(BaseModel):
    """PUT /sessions/{session_id} の Request Body"""
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(max_length=500)

class SessionUpdate(BaseModel):
    """PATCH /sessions/{session_id} の Request Body"""
    # 空文字で更新は許可しない
    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )
    description: str | None = Field(
        default=None,
        max_length=500,
    )

class MessageCreate(BaseModel):
    """POST /sessions/{session_id}/messages の Request Body"""
    message: str = Field(
        min_length=1,
        max_length=5000,
    )

class MessageResponse(BaseModel):
    """POST /sessions/{session_id}/messages の Response Body"""
    session_id: str
    message: str
    answer: str
