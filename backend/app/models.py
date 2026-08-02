"""
Pydanticモデル
（主に Request / Response のデータ構造と型を定義・検証する ために使う）
"""

from datetime import datetime

from pydantic import BaseModel, Field

# POST /sessions の Request Body 用
class SessionCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)     # Session タイトル
    description: str = Field(default="", max_length=500) # Session 概要

# POST /sessions の Response 用
class SessionResponse(BaseModel):
    session_id: str      # AgentCore Session ID
    title: str           # Session タイトル
    description: str     # Session 概要
    created_at: datetime # 作成日
    updated_at: datetime # 更新日

# GET /sessions の Response 用
class SessionListResponse(BaseModel):
    items: list[SessionResponse] # 全 Session の一覧
    count: int                   # 件数

# PUT /sessions/{session_id} 用
class SessionReplace(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(max_length=500)

# PATCH /sessions/{session_id} 用
class SessionUpdate(BaseModel):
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
