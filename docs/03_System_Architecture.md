<!-- omit in toc -->
# 03 System Architecture

- [1. システム概要](#1-システム概要)
- [2. 設計方針](#2-設計方針)
- [3. システム構成図](#3-システム構成図)
- [4. 各コンポーネントの役割](#4-各コンポーネントの役割)
- [5. API の役割](#5-api-の役割)
- [6. チャット処理のデータフロー](#6-チャット処理のデータフロー)
- [7. シーケンス図](#7-シーケンス図)
- [8. Session 管理](#8-session-管理)
- [9. MVP の対象範囲](#9-mvp-の対象範囲)
- [10. 今後の拡張予定](#10-今後の拡張予定)
- [11. まとめ](#11-まとめ)

---

## 1. システム概要

本システムは、FastAPI で構築した REST API から Amazon Bedrock AgentCore Runtime を呼び出し、  
AI Agent と対話できるバックエンドアプリケーションである  

本フェーズでは、AI Agent を組み込んだアプリケーションを開発しながら、  
HTTP メソッド、ルーティング、Request / Response、Session 管理、ステートレスな API 設計を理解することを目的とする  

最終的には React フロントエンド、認証機能、データ分析基盤と連携する Business Insight Agent へ拡張する  

---

## 2. 設計方針

本システムは、以下の方針で設計する

- 構成は今回の目的を達成するための最小構成とする
- FastAPI と REST API の理解を優先する
- 1つの API に1つの役割を持たせる
- AgentCore Runtime との連携をシンプルに実現する
- FastAPI 自身は会話状態を保持しない
- Session ID を利用して AgentCore Runtime 側で会話を継続する
- 将来的に React、Cognito、DynamoDB、Tool、MCP、データ分析基盤を追加できる構成とする

本フェーズでは、データベースや認証機能は導入せず、HTTP メソッドの使い分けと AgentCore Runtime 連携に集中する

---

## 3. システム構成図

```mermaid
flowchart TD
    A[Browser / Swagger UI]
    B[FastAPI]
    C[Amazon Bedrock AgentCore Runtime]
    D[AI Agent]
    E[Amazon Bedrock / Claude]

    A -->|HTTP Request| B
    B -->|Invoke Runtime| C
    C --> D
    D -->|Model Invocation| E
    E -->|Generated Response| D
    D --> C
    C -->|Runtime Response| B
    B -->|JSON Response| A
```

FastAPI は HTTP Request を受け取り、HTTP メソッドとパスに対応する処理へ振り分ける

例えば、`POST /chat` を受信した場合は AgentCore Runtime を呼び出し、  
AI Agent の回答を JSON Response としてクライアントへ返す

---

## 4. 各コンポーネントの役割

| コンポーネント | 役割 |
|---|---|
| Browser / Swagger UI | API を呼び出し、Request を送信する |
| FastAPI | HTTP Request を受信し、メソッドとパスに対応する処理へ振り分ける |
| AgentCore Runtime | AI Agent を実行し、Session ID に対応する会話を処理する |
| AI Agent | Prompt を構築し、Claude を呼び出す |
| Claude | 入力されたコンテキストをもとに回答を生成する |

### FastAPI の役割

FastAPI は、HTTP メソッドとパスの組み合わせに応じて実行する処理を決定する

```python
@app.get("/greeting")
def greeting():
    return {"message": "Hello!"}
```

上記の場合、`GET /greeting` を受信すると `greeting()` が実行される

```python
@app.post("/chat")
def chat():
    # AgentCore Runtime を呼び出す処理
    ...
```

上記の場合、`POST /chat` を受信すると `chat()` が実行され、その処理内で AgentCore Runtime を呼び出す

AgentCore Runtime が GET や POST を判断するのではなく、  
FastAPI が HTTP Request を受け取り、どの処理を実行するかを判断する

```text
HTTP Request
        │
        ▼
FastAPI Router
        │
        ├── GET /greeting     → greeting()
        ├── POST /chat        → chat()
        ├── GET /sessions     → get_sessions()
        └── PATCH /sessions/* → update_session()
```

---

## 5. API の役割

1つの API は、原則として1つの役割だけを持つ

| Method | Endpoint | 役割 |
|---|---|---|
| GET | `/greeting` | 固定メッセージを取得する |
| POST | `/chat` | AI Agent へメッセージを送信する |
| GET | `/sessions` | Session 一覧を取得する |
| POST | `/sessions` | Session を新規作成する |
| GET | `/sessions/{id}` | 指定した Session を取得する |
| PUT | `/sessions/{id}` | Session 情報全体を置き換える |
| PATCH | `/sessions/{id}` | Session 情報の一部を更新する |
| DELETE | `/sessions/{id}` | Session を削除する |

API の詳細な Request、Response、Status Code、HTTP メソッドの採用理由は `04_API_Design.md` に記載する

---

## 6. チャット処理のデータフロー

`POST /chat` のデータフローは以下の通りとなる

```mermaid
flowchart TD
    A[User]
    B[POST /chat]
    C[FastAPI]
    D[Request Validation]
    E[AgentCore Runtime Invoke]
    F[AI Agent]
    G[Claude]
    H[JSON Response]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> F
    F --> E
    E --> C
    C --> H
    H --> A
```

### データの流れ

```text
ユーザー
   │
   │ POST /chat
   │ message
   │ runtimeSessionId
   ▼
FastAPI
   │
   │ Request を検証
   │ Session ID とメッセージを取得
   ▼
AgentCore Runtime
   │
   │ 同じ Session ID に対応する会話を処理
   ▼
AI Agent
   │
   ▼
Claude
   │
   │ 回答を生成
   ▼
AgentCore Runtime
   │
   ▼
FastAPI
   │
   │ JSON Response を生成
   ▼
ユーザー
```

FastAPI は受信したメッセージと Session ID を AgentCore Runtime へ渡し、Runtime から返却された回答をクライアント向けの JSON に整形する

---

## 7. シーケンス図

```mermaid
sequenceDiagram
    actor User
    participant Client as Browser / Swagger UI
    participant API as FastAPI
    participant Runtime as AgentCore Runtime
    participant Agent as AI Agent
    participant Model as Claude

    User->>Client: メッセージを入力
    Client->>API: POST /chat<br/>message + runtimeSessionId
    API->>API: Request を検証
    API->>Runtime: Runtime を Invoke
    Runtime->>Agent: Agent を実行
    Agent->>Model: Prompt / Context を送信
    Model-->>Agent: 回答を返却
    Agent-->>Runtime: Agent の応答
    Runtime-->>API: Runtime Response
    API-->>Client: JSON Response
    Client-->>User: AI の回答を表示
```

### シーケンス図から分かること

- クライアントは FastAPI に対して HTTP Request を送信する
- FastAPI は Request を検証し、AgentCore Runtime を呼び出す
- AgentCore Runtime は AI Agent を実行する
- AI Agent は Claude へ Prompt と Context を送信する
- 生成された回答は、呼び出し元と逆の順序でクライアントへ返却される

---

## 8. Session 管理

### FastAPI はステートレス

FastAPI は、基本的に前回の Request の状態を保持しない

```text
Request 1
POST /chat
message: 私の名前は Taro です
```

```text
Request 2
POST /chat
message: 私の名前を覚えていますか？
```

上記の2つの Request は、FastAPI から見ると独立した別の Request である

### Session ID による会話継続

会話を継続するため、クライアントは Request のたびに Session ID を送信する

```text
Client
   │
   │ message
   │ runtimeSessionId
   ▼
FastAPI
   │
   │ runtimeSessionId を受け渡す
   ▼
AgentCore Runtime
   │
   └── Session に対応する会話を処理
```

同じ Session ID を利用した場合、同じ会話として扱われる  
異なる Session ID を利用した場合、新しい会話として扱われる

### Session 管理の役割

| コンポーネント | Session に関する役割 |
|---|---|
| Client | Session ID を保持し、Request のたびに送信する |
| FastAPI | Session ID を受信し、AgentCore Runtime へ渡す |
| AgentCore Runtime | Session ID に対応する会話を処理する |

この構成により、FastAPI はステートレスなまま、会話の継続性を実現できる

---

## 9. MVP の対象範囲

本フェーズでは、以下を実装対象とする

```text
Browser / Swagger UI
        ↓
FastAPI
        ↓
AgentCore Runtime
        ↓
Claude
```

### 実装対象

- FastAPI の起動
- REST API の実装
- Swagger UI からの動作確認
- AgentCore Runtime の Invoke
- Session ID を利用した継続会話
- HTTP メソッドごとの処理の実装
- Request / Response の定義
- HTTP Status Code の確認

### 本フェーズでは実装しないもの

- React フロントエンド
- Cognito 認証
- DynamoDB への永続化
- AgentCore Memory
- Tool
- MCP
- データ分析基盤
- 本番環境への API デプロイ

対象範囲を限定することで、1週間程度の期間内に REST API と AgentCore Runtime 連携の理解を確実に深める

---

## 10. 今後の拡張予定

```mermaid
flowchart TD
    A[React]
    B[FastAPI]
    C[Amazon Cognito]
    D[AgentCore Runtime]
    E[AgentCore Tool / MCP]
    F[Amazon Athena]
    G[Amazon Redshift]
    H[Amazon S3 / AWS Glue]

    A --> B
    B --> C
    B --> D
    D --> E
    E --> F
    E --> G
    H --> F
    H --> G
```

### 拡張フェーズ

1. React によるチャット UI の構築
2. Cognito によるユーザー認証
3. DynamoDB による Session メタデータの永続化
4. Tool / MCP による外部機能連携
5. S3、Glue、Athena、Redshift によるデータ分析基盤の構築
6. 自然言語でデータ分析を実行する Business Insight Agent への発展

---

## 11. まとめ

本システムでは、FastAPI が HTTP Request の受付とルーティングを担当し、  
AgentCore Runtime が AI Agent の実行と Session ID に対応する会話処理を担当する

FastAPI 自身は会話状態を保持せず、クライアントが Request のたびに Session ID を送信することで、  
ステートレスな API と会話の継続性を両立する

次のドキュメント `04_API_Design.md` では、  
各 API の Request、Response、Status Code、HTTP メソッドの採用理由を詳細に設計する

---
