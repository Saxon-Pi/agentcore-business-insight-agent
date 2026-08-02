<!-- omit in toc -->
# 06 AgentCore Integration

FastAPI と Amazon Bedrock AgentCore Runtime を連携し、  
Session を利用した AI チャット API を構築する

本章では、FastAPI・Session Repository・AgentCore Runtime の役割を整理し、  
Request が AI の回答になるまでのデータフローを理解する

---

<!-- omit in toc -->
# 目次

- [1. 概要](#1-概要)
- [2. 目的](#2-目的)
- [3. システム構成](#3-システム構成)
- [4. 各コンポーネントの役割](#4-各コンポーネントの役割)
- [5. データフロー](#5-データフロー)
- [6. シーケンス図](#6-シーケンス図)
- [7. AgentCoreClient を作成する理由](#7-agentcoreclient-を作成する理由)
- [8. Session ID の役割](#8-session-id-の役割)
- [9. Runtime Invoke](#9-runtime-invoke)
- [10. Message API](#10-message-api)
- [11. 例外処理](#11-例外処理)
- [12. 動作確認](#12-動作確認)
- [13. まとめ](#13-まとめ)

---

# 1. 概要

FastAPI は HTTP リクエストを受け付ける Web API サーバーであり、  
AgentCore Runtime は AI Agent を実行するための実行基盤である

本システムでは両者の役割を分離し、  
FastAPI は HTTP・入力検証・Session 管理を担当し、  
AgentCore Runtime は AI との会話・推論のみを担当する

---

# 2. 目的

本章では以下を理解することを目的とする

- FastAPI と AgentCore Runtime の役割
- AgentCoreClient を利用する理由
- Session ID がどのように受け渡されるか
- Request から Response までの処理の流れ
- Runtime を利用する AI Web アプリケーションの構成

---

# 3. システム構成

```text
Client (Swagger UI / React)
            │
            ▼
        FastAPI
            │
    ┌───────┴────────┐
    ▼                ▼
Session Repository   AgentCoreClient
                         │
                         ▼
                 AgentCore Runtime
                         │
                         ▼
                     AI Agent
                         │
                         ▼
                      Claude
```

---

# 4. 各コンポーネントの役割

| コンポーネント | 役割 |
|---------------|------|
| Client | Session ID と Message を送信する |
| FastAPI | HTTP Request の受付、入力検証、Session 存在確認、Response の生成 |
| Session Repository | Session のメタデータ（タイトル・説明など）を管理する |
| AgentCoreClient | AgentCore Runtime との通信を担当する |
| AgentCore Runtime | Session ごとの会話履歴を管理し AI Agent を実行する |
| AI Agent | Prompt を組み立て、LLM を呼び出す |
| Claude | 回答を生成する |

FastAPI は AI の回答を生成しない

AgentCore Runtime を利用して AI Agent を呼び出し、  
その結果を Client へ返却する

---

# 5. データフロー

```text
① Client が Message を送信
POST /sessions/{session_id}/messages
        │
        ▼
② FastAPI が Request を受け取る
        │
        ▼
③ Pydantic により Request Body を検証
        │
        ▼
④ Session Repository で Session ID の存在を確認
        │
        ▼
⑤ AgentCoreClient が Runtime を Invoke
        │
        ▼
⑥ AgentCore Runtime が AI Agent を実行
        │
        ▼
⑦ Claude が回答を生成
        │
        ▼
⑧ Runtime が回答を返却
        │
        ▼
⑨ FastAPI が JSON Response を返却
```

---

# 6. シーケンス図

```mermaid
sequenceDiagram

actor User

participant Client
participant FastAPI
participant Repository
participant AgentCoreClient
participant Runtime
participant Claude

User->>Client: Message入力

Client->>FastAPI: POST /sessions/{id}/messages

FastAPI->>FastAPI: Request検証

FastAPI->>Repository: Session存在確認

Repository-->>FastAPI: OK

FastAPI->>AgentCoreClient: invoke(session_id, message)

AgentCoreClient->>Runtime: Runtime Invoke

Runtime->>Claude: Prompt送信

Claude-->>Runtime: 回答

Runtime-->>AgentCoreClient: Response

AgentCoreClient-->>FastAPI: Response

FastAPI-->>Client: JSON Response
```

---

# 7. AgentCoreClient を作成する理由

AgentCore Runtime との通信を main.py に直接実装すると、  
HTTP 処理と AI Runtime の処理が混在してしまう

そのため AgentCoreClient を作成し、Runtime との通信を専用クラスへ切り出す

役割を分離することで、

- main.py は HTTP API に集中できる
- Runtime の実装変更に強くなる
- テストしやすくなる

というメリットがある

---

# 8. Session ID の役割

Session ID は FastAPI と AgentCore Runtime を結び付ける重要な情報である

FastAPI は Session ID を保持・検証し、  
AgentCore Runtime は Session ID ごとの会話履歴を保持する

```text
Session Repository

Session ID
├── title
├── description
└── created_at

↓

AgentCore Runtime

Session ID
└── Conversation History
```

---

# 9. Runtime Invoke

FastAPI は AgentCoreClient を利用して Runtime を呼び出す

```text
POST /sessions/{session_id}/messages
        │
        ▼
AgentCoreClient.invoke()
        │
        ▼
AgentCore Runtime
        │
        ▼
AI Response
```

---

# 10. Message API

```text
POST /sessions/{session_id}/messages
```

Request

```json
{
    "message": "こんにちは"
}
```

Response

```json
{
    "message": "こんにちは！"
}
```

同じ Session ID を利用すると会話履歴が引き継がれる

---

# 11. 例外処理

FastAPI は Runtime を呼び出す前に入力を検証する

| 状況 | Status Code |
|------|-------------|
| Request 成功 | 200 OK |
| Request Body 不正 | 422 Unprocessable Entity |
| Session が存在しない | 404 Not Found |
| Runtime 呼び出し失敗 | 502 Bad Gateway |
| Runtime Timeout | 504 Gateway Timeout |

---

# 12. 動作確認

以下を確認する

- POST /sessions/{session_id}/messages が実行できる
- AgentCore Runtime の回答を取得できる
- 同じ Session ID で会話が継続する
- 異なる Session ID で会話が分離される
- 存在しない Session ID では 404 が返る

---

# 13. まとめ

FastAPI は HTTP API と Session 管理を担当し、  
AgentCore Runtime は AI Agent の実行を担当する

両者の役割を分離することで、  
保守性・拡張性の高い AI Web アプリケーションを構築できる

次章では AgentCoreClient を実装し、FastAPI から AgentCore Runtime を呼び出す

---
