<!-- omit in toc -->
# 05 FastAPI

FastAPI を利用して、[04_API_Design.md](04_API_Design.md) で設計した REST API を実装する

本ドキュメントでは、  
FastAPI の役割、プロジェクト構成、Request / Response モデル、Session Repository、  
AgentCore Runtime 連携、例外処理、Swagger UI、テスト方針、実装順序を整理する

- [1. FastAPI の役割](#1-fastapi-の役割)
- [2. FastAPI を採用する理由](#2-fastapi-を採用する理由)
- [3. 実装対象](#3-実装対象)
- [4. プロジェクト構成](#4-プロジェクト構成)
- [5. Request から Response までの流れ](#5-request-から-response-までの流れ)
- [6. FastAPI アプリケーションの起動](#6-fastapi-アプリケーションの起動)
- [7. ルーティング](#7-ルーティング)
- [8. Pydantic によるモデル定義](#8-pydantic-によるモデル定義)
- [9. Session Repository](#9-session-repository)
- [10. HTTP メソッドごとの実装方針](#10-http-メソッドごとの実装方針)
- [11. AgentCore Runtime 連携](#11-agentcore-runtime-連携)
- [12. Session ID の受け渡し](#12-session-id-の受け渡し)
- [13. 例外処理と Status Code](#13-例外処理と-status-code)
- [14. Swagger UI](#14-swagger-ui)
- [15. REST API 動作確認結果](#15-rest-api-動作確認結果)
- [16. テスト方針](#16-テスト方針)
- [17. 実装順序](#17-実装順序)
- [18. MVP 完了後の拡張](#18-mvp-完了後の拡張)
- [19. まとめ](#19-まとめ)
- [補足（Session の管理構成）](#補足session-の管理構成)
- [補足（GET と POST は同じ URL で作成できるか？）](#補足get-と-post-は同じ-url-で作成できるか)

---

## 1. FastAPI の役割

FastAPI は、クライアントから送信された HTTP Request を受信し、  
HTTP メソッドとパスに対応する処理を実行する  

```text
HTTP Request
        │
        ▼
FastAPI Router
        │
        ├── GET /greeting
        ├── POST /sessions
        ├── GET /sessions
        ├── PUT /sessions/{session_id}
        ├── PATCH /sessions/{session_id}
        ├── DELETE /sessions/{session_id}
        └── POST /sessions/{session_id}/messages
```

FastAPI は、Request の受付、入力検証、処理の振り分け、Response の生成を担当する

AI の推論そのものは FastAPI ではなく AgentCore Runtime が担当する

### 役割分担

| コンポーネント | 主な役割 |
|---|---|
| FastAPI | HTTP Request 受付、ルーティング、入力検証、Response 生成 |
| Session Repository | Session メタデータの保持・取得・更新・削除 |
| AgentCore Client | AgentCore Runtime の Invoke |
| AgentCore Runtime | AI Agent の実行、Session に対応する会話処理 |
| Claude | 回答生成 |

---

## 2. FastAPI を採用する理由

FastAPI を採用する理由は以下の通り

- Python で実装できる
- 型ヒントを活用できる
- Pydantic による入力検証が利用できる
- OpenAPI 仕様を自動生成できる
- Swagger UI が自動生成される
- 非同期処理に対応している
- API 実装を比較的少ないコードで記述できる
- AgentCore Runtime と同じ Python エコシステムで開発できる

本プロジェクトでは、API 設計と HTTP メソッドの理解を優先するため、  
Swagger UI を利用して各 API を確認できる点も重要である

---

## 3. 実装対象

本フェーズでは、以下の API を実装する

| Method | Endpoint | 実装内容 |
|---|---|---|
| GET | `/greeting` | 固定メッセージを返す |
| POST | `/sessions` | Session を作成する |
| GET | `/sessions` | Session 一覧を取得する |
| GET | `/sessions/{session_id}` | Session を取得する |
| PUT | `/sessions/{session_id}` | Session 情報を全置換する |
| PATCH | `/sessions/{session_id}` | Session 情報を部分更新する |
| DELETE | `/sessions/{session_id}` | Session を削除する |
| POST | `/sessions/{session_id}/messages` | AgentCore Runtime を Invoke する |

本フェーズでは、Session メタデータを FastAPI プロセス内のメモリで保持する

---

## 4. プロジェクト構成

学習目的を考慮し、過剰に細分化しない最小構成とする

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── models.py
│   ├── repository.py
│   └── agentcore_client.py
│
├── tests/
│   ├── __init__.py
│   └── test_api.py
│
├── pyproject.toml
└── README.md
```

### 各ファイルの役割

| ファイル | 役割 |
|---|---|
| `app/main.py` | FastAPI アプリケーション作成、ルーティング、HTTP 処理 |
| `app/models.py` | Pydantic による Request / Response モデル |
| `app/repository.py` | Session メタデータのインメモリ管理 |
| `app/agentcore_client.py` | AgentCore Runtime の Invoke 処理 |
| `tests/test_api.py` | API の動作確認 |
| `pyproject.toml` | Python バージョン、依存ライブラリ、テスト設定 |
| `README.md` | 起動方法、API 利用方法、開発メモ |

### 分割する理由

`main.py` にすべての処理を書くこともできるが、以下の役割を分離する

```text
main.py
└── HTTP に関する処理

models.py
└── データ構造と入力検証

repository.py
└── Session データの操作

agentcore_client.py
└── AgentCore Runtime との通信
```

役割を分けることで、コードの変更箇所が分かりやすくなり、テストや将来の拡張もしやすくなる

---

## 5. Request から Response までの流れ

例として、`POST /sessions/{session_id}/messages` の処理を示す

```mermaid
sequenceDiagram
    actor User
    participant Client as Swagger UI / Client
    participant API as FastAPI
    participant Model as Pydantic
    participant Repository as Session Repository
    participant AgentCore as AgentCore Client
    participant Runtime as AgentCore Runtime

    User->>Client: Message を入力
    Client->>API: POST /sessions/{session_id}/messages
    API->>Model: Request Body を検証
    Model-->>API: 検証済みデータ
    API->>Repository: Session の存在確認
    Repository-->>API: Session
    API->>AgentCore: invoke(session_id, message)
    AgentCore->>Runtime: Runtime Invoke
    Runtime-->>AgentCore: AI Agent の回答
    AgentCore-->>API: answer
    API-->>Client: JSON Response
    Client-->>User: 回答表示
```

### 処理手順

1. クライアントが FastAPI へ Request を送信する
2. FastAPI が Path Parameter と Request Body を受信する
3. Pydantic が Request Body を検証する
4. Repository で Session の存在を確認する
5. AgentCore Client が Runtime を Invoke する
6. FastAPI が AI の回答を Response モデルへ変換する
7. JSON Response をクライアントへ返す

---

## 6. FastAPI アプリケーションの起動

### 最小構成

```python
from fastapi import FastAPI

app = FastAPI(
    title="AI Business Insight Agent API",
    version="0.1.0",
)


@app.get("/greeting")
def greeting() -> dict[str, str]:
    return {"message": "Hello!"}
```

### 起動コマンド

```bash
uvicorn app.main:app --reload
```

各要素の意味は以下の通り

```text
app.main
├── app ディレクトリ
└── main.py

:app
└── main.py 内の FastAPI インスタンス

--reload
└── ファイル変更時に開発サーバーを再起動
```

### 開発用 URL

```text
API
http://127.0.0.1:8000

Swagger UI
http://127.0.0.1:8000/docs

OpenAPI JSON
http://127.0.0.1:8000/openapi.json
```

---

## 7. ルーティング

FastAPI では、デコレーターによって HTTP メソッドとパスを関数へ関連付ける

```python
@app.get("/greeting")
def greeting():
    ...
```

```python
@app.post("/sessions")
def create_session():
    ...
```

```python
@app.put("/sessions/{session_id}")
def replace_session(session_id: str):
    ...
```

```python
@app.patch("/sessions/{session_id}")
def update_session(session_id: str):
    ...
```

```python
@app.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    ...
```

### Path Parameter

```python
@app.get("/sessions/{session_id}")
def get_session(session_id: str):
    ...
```

Request が以下の場合、

```http
GET /sessions/session-001
```

`session_id` には `session-001` が渡される

### Query Parameter

```python
@app.get("/sessions")
def list_sessions(limit: int = 20):
    ...
```

```http
GET /sessions?limit=10
```

この場合、`limit` には `10` が渡される

MVP では Query Parameter による Pagination は必須としないが、将来の拡張候補とする

---

## 8. Pydantic によるモデル定義

FastAPI は Pydantic モデルを利用して Request / Response を定義できる

### Session 作成 Request

```python
from pydantic import BaseModel, Field


class SessionCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)
```

### Session 全置換 Request

```python
class SessionReplace(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(max_length=500)
```

PUT では、変更可能な項目をすべて必須とする

### Session 部分更新 Request

```python
class SessionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
```

PATCH では、更新対象だけを受け取るため各項目を Optional とする

ただし、すべて未指定の Request はアプリケーション側で `400 Bad Request` とする

### Message Request

```python
class MessageCreate(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
```

### Session Response

```python
from datetime import datetime


class SessionResponse(BaseModel):
    session_id: str
    title: str
    description: str
    created_at: datetime
    updated_at: datetime
```

### Response Model の指定

```python
@app.post(
    "/sessions",
    response_model=SessionResponse,
    status_code=201,
)
def create_session(request: SessionCreate) -> SessionResponse:
    ...
```

Response Model を指定することで、以下が可能になる

- Response の型を明確にする
- 不要なフィールドを除外する
- OpenAPI に Response Schema を出力する
- 実装と API 設計の不一致を検出しやすくする

---

## 9. Session Repository

MVP では、Session メタデータを辞書で管理する

### データ構造

```python
sessions: dict[str, SessionResponse] = {}
```

### Repository の役割

```python
class SessionRepository:
    def create(self, request: SessionCreate) -> SessionResponse:
        ...

    def list(self) -> list[SessionResponse]:
        ...

    def get(self, session_id: str) -> SessionResponse | None:
        ...

    def replace(
        self,
        session_id: str,
        request: SessionReplace,
    ) -> SessionResponse | None:
        ...

    def update(
        self,
        session_id: str,
        request: SessionUpdate,
    ) -> SessionResponse | None:
        ...

    def delete(self, session_id: str) -> bool:
        ...
```

### Repository を分離する理由

FastAPI の Route 関数からデータ操作を分離することで、HTTP 処理とデータ操作の役割を分けられる

```text
Route
└── HTTP Request / Response

Repository
└── Session の CRUD
```

将来的に DynamoDB を導入する場合も、Repository の内部実装を差し替えることで対応しやすくなる

### MVP の制約

- FastAPI 再起動時にデータが消える
- 複数プロセスではデータを共有できない
- 本番環境では利用しない

今回の目的は HTTP メソッドと API 設計の理解であるため、この制約を許容する

---

## 10. HTTP メソッドごとの実装方針

### GET

データを取得する

```python
@app.get("/sessions", response_model=SessionListResponse)
def list_sessions() -> SessionListResponse:
    sessions = repository.list()

    return SessionListResponse(
        items=sessions,
        count=len(sessions),
    )
```

GET ではリソースを変更しない

### POST

新しいリソースを作成する、または処理を実行する

```python
@app.post(
    "/sessions",
    response_model=SessionResponse,
    status_code=201,
)
def create_session(request: SessionCreate) -> SessionResponse:
    return repository.create(request)
```

同じ Request を繰り返すと複数の Session が作成されるため、非冪等である

### PUT

変更可能な Session 情報を全置換する

```python
@app.put(
    "/sessions/{session_id}",
    response_model=SessionResponse,
)
def replace_session(
    session_id: str,
    request: SessionReplace,
) -> SessionResponse:
    ...
```

`title` と `description` を両方必須とする

### PATCH

Session の一部を更新する

```python
@app.patch(
    "/sessions/{session_id}",
    response_model=SessionResponse,
)
def update_session(
    session_id: str,
    request: SessionUpdate,
) -> SessionResponse:
    ...
```

未指定項目は既存値を維持する

### DELETE

Session を削除する

```python
from fastapi import Response, status


@app.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_session(session_id: str) -> Response:
    ...
```

成功時は Response Body を返さない

---

## 11. AgentCore Runtime 連携

AgentCore Runtime の呼び出し処理は `agentcore_client.py` に分離する

### インターフェース

```python
class AgentCoreClient:
    def invoke(
        self,
        session_id: str,
        message: str,
    ) -> str:
        ...
```

FastAPI 側は AgentCore の詳細を意識せず、Session ID と Message を渡す

```python
answer = agentcore_client.invoke(
    session_id=session_id,
    message=request.message,
)
```

### 分離する理由

- HTTP 処理と AWS SDK 呼び出しを分離できる
- Runtime ARN や Payload 形式を一箇所で管理できる
- テスト時に Fake Client へ差し替えやすい
- AgentCore 側の仕様変更の影響範囲を限定できる

### 想定する処理

```text
FastAPI
   │
   │ session_id
   │ message
   ▼
AgentCoreClient
   │
   │ runtimeSessionId
   │ payload
   ▼
AgentCore Runtime
   │
   ▼
Response
```

### 環境変数

AgentCore Runtime の識別情報はコードへ直接記載せず、環境変数から取得する

```text
AWS_REGION
AGENTCORE_RUNTIME_ARN
```

必要に応じて AWS Profile も開発環境側で設定する

```text
AWS_PROFILE
```

---

## 12. Session ID の受け渡し

本 API では、Session ID を URL Path で表現する

```http
POST /sessions/session-001/messages
```

FastAPI は Path Parameter から `session_id` を取得する

```python
@app.post("/sessions/{session_id}/messages")
def create_message(
    session_id: str,
    request: MessageCreate,
):
    ...
```

取得した Session ID を AgentCore Runtime の `runtimeSessionId` として利用する

```python
answer = agentcore_client.invoke(
    session_id=session_id,
    message=request.message,
)
```

### 役割

| コンポーネント | Session ID に関する役割 |
|---|---|
| Client | Session ID を保持し、URL Path に含める |
| FastAPI | Session の存在確認後、Runtime へ渡す |
| AgentCore Runtime | 同じ Session ID の会話を継続する |

### Session ID の生成

`POST /sessions` 実行時に、サーバー側で Session ID を生成する

AgentCore Runtime の制約を満たす長さと形式を採用する

MVP では UUID などを利用する想定とするが、  
実装前に AgentCore Runtime の Session ID 仕様を確認する

---

## 13. 例外処理と Status Code

FastAPI では `HTTPException` を利用して HTTP エラーを返す

### 404 Not Found

```python
from fastapi import HTTPException, status


session = repository.get(session_id)

if session is None:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={
            "code": "SESSION_NOT_FOUND",
            "message": "指定された Session は存在しません。",
        },
    )
```

### 400 Bad Request

PATCH で更新項目が1つも指定されていない場合

```python
if request.title is None and request.description is None:
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail={
            "code": "INVALID_SESSION_UPDATE",
            "message": "更新対象を1つ以上指定してください。",
        },
    )
```

### AgentCore 呼び出し失敗

```python
try:
    answer = agentcore_client.invoke(
        session_id=session_id,
        message=request.message,
    )
except AgentCoreTimeoutError as error:
    raise HTTPException(
        status_code=status.HTTP_504_GATEWAY_TIMEOUT,
        detail={
            "code": "AGENTCORE_TIMEOUT",
            "message": "AI Agent の応答がタイムアウトしました。",
        },
    ) from error
except AgentCoreInvocationError as error:
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail={
            "code": "AGENTCORE_INVOCATION_FAILED",
            "message": "AI Agent の呼び出しに失敗しました。",
        },
    ) from error
```

### Status Code の定数

数値を直接記載するより、FastAPI の `status` 定数を利用する

```python
status.HTTP_200_OK
status.HTTP_201_CREATED
status.HTTP_204_NO_CONTENT
status.HTTP_400_BAD_REQUEST
status.HTTP_404_NOT_FOUND
status.HTTP_422_UNPROCESSABLE_CONTENT
status.HTTP_500_INTERNAL_SERVER_ERROR
status.HTTP_502_BAD_GATEWAY
status.HTTP_504_GATEWAY_TIMEOUT
```

---

## 14. Swagger UI

### FastAPI が自動生成する Swagger UI
FastAPI は OpenAPI Specification に基づいて API ドキュメントを自動生成する  
ブラウザから各 API を実行できるため、実装・動作確認・仕様共有を効率的に行える

```text
http://127.0.0.1:8000/docs
```

![APIドキュメント](./images/05-00_api-docs.png)

Swagger UI では以下を確認する

- HTTP メソッド
- Endpoint
- Path Parameter
- Request Body
- Response Schema
- Status Code
- 入力検証エラー
- AgentCore Runtime の応答

## 15. REST API 動作確認結果

### 15.1 GET /greeting

#### 期待結果

```json
{
  "message": "Hello!"
}
```

#### 実行結果

![GET /greeting](./images/05-01_api-greeting.png)

### 15.2 POST /sessions

#### 期待結果

- `201 Created`
- Session ID が生成される
- `Location` Header が返る

#### 実行結果

Session 作成（1回目）

![POST /sessions 1](./images/05-02_api-post-sessions-01.png)

`Location` Header が返却されることを確認

![Location Header](./images/05-02-1_location-header.png)

Session 作成（2回目）

![POST /sessions 2](./images/05-03_api-post-sessions-02.png)

### 15.3 GET /sessions

#### 期待結果

- `200 OK`
- Session 一覧が返る
- `count` に件数が入る

#### 実行結果

Session 一覧取得

![GET /sessions](./images/05-04_api-get-sessions.png)

### 15.4 GET /sessions/{session_id}

#### 期待結果

- `200 OK`
- 指定した Session が返る
- 存在しない場合は `404 Not Found` 

#### 実行結果

Session ID から特定のセッションを取得

![GET /sessions/{session_id}](./images/05-05_api-get-session.png)

Session ID が存在しない場合は `404 Not Found`

![404 Not Found](./images/05-05-1_404-not-found.png)

### 15.5 PUT /sessions/{session_id}

#### 期待結果

- `title` と `description` を全置換する
- 項目不足時は `422 Unprocessable Content`
- 存在しない Session ID は `404 Not Found` 

#### 実行結果

Session 置換

![PUT /sessions/{session_id}](./images/05-06_api-replace-session.png)

項目不足時は `422 Unprocessable Content`

![PUT /sessions/{session_id}](./images/05-06-1_422-unprocessable-entity.png)

### 15.6 PATCH /sessions/{session_id}

#### 期待結果

- 指定項目だけ更新する
- 更新項目未指定時は `400 Bad Request`
- 存在しない Session ID は `404 Not Found`

#### 実行結果

Session 更新

![PATCH /sessions/{session_id}](./images/05-07_api-update-session.png)

更新項目未指定時は `400 Bad Request`

![PATCH /sessions/{session_id}](./images/05-07-1_bad-request.png)

### 15.7 DELETE /sessions/{session_id}

#### 期待結果

- `204 No Content`
- 削除後に再取得すると `404 Not Found`

#### 実行結果

Session 削除

![DELETE /sessions/{session_id}](./images/05-08_api-delete-session.png)

削除後の一覧確認

![GET /sessions](./images/05-09_api-get-sessions.png)

### 15.8 POST /sessions/{session_id}/messages

#### 期待結果

- AI Agent の回答が返る
- 同じ Session ID で会話が継続する
- 異なる Session ID では会話が分離される

#### 実行結果

AgentCore Runtime 連携後に追加する

---

## 16. テスト方針

FastAPI の `TestClient` を利用して API をテストする

### 対象

- 正常系
- 入力検証
- 存在しない Session
- PUT と PATCH の違い
- DELETE の冪等性に関する最終状態
- AgentCore Client 呼び出し
- Session ID の受け渡し

### テスト例

```python
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_greeting() -> None:
    response = client.get("/greeting")

    assert response.status_code == 200
    assert response.json() == {"message": "Hello!"}
```

### AgentCore Client のテスト

実際の Runtime を毎回呼ぶと、料金・実行時間・外部依存が発生する

そのため、API の単体テストでは Fake Client を利用する

```python
class FakeAgentCoreClient:
    def invoke(
        self,
        session_id: str,
        message: str,
    ) -> str:
        return f"Echo: {message}"
```

実際の AgentCore Runtime との接続確認は、結合テストまたは Swagger UI で実施する

### テストの分離

```text
Unit Test
└── Fake Client を利用

Integration Test
└── 実際の AgentCore Runtime を Invoke
```

---

## 17. 実装順序

期限内に確実に完成させるため、以下の順序で実装する

### Step 1：FastAPI 最小起動

- `backend/` 作成
- `pyproject.toml` 作成
- `main.py` 作成
- `GET /greeting`
- Swagger UI 確認

### Step 2：モデル定義

- `models.py`
- Session Request / Response
- Message Request / Response
- Pydantic の入力検証確認

### Step 3：Session Repository

- `repository.py`
- Session の Create / Read
- POST / GET を実装

### Step 4：Update / Delete

- PUT
- PATCH
- DELETE
- Status Code と冪等性の挙動確認

### Step 5：AgentCore Client

- `agentcore_client.py`
- Runtime Invoke
- Runtime ARN・Region の環境変数化

### Step 6：Message API

- `POST /sessions/{session_id}/messages`
- Session ID の受け渡し
- 継続会話の確認
- Session ID 変更時の分離確認

### Step 7：テスト

- FastAPI TestClient
- Fake AgentCore Client
- 正常系・異常系
- HTTP メソッドごとの挙動確認

### Step 8：ドキュメント

- `05_FastAPI.md` を実装結果に合わせて更新
- README 更新
- Swagger UI のスクリーンショット
- ブログ記事の材料整理

---

## 18. MVP 完了後の拡張

### React

Swagger UI の代わりにチャット画面から API を呼び出す

### Cognito

認証済みユーザーだけが API を利用できるようにする

### DynamoDB

インメモリ Repository を DynamoDB Repository へ置き換える

### AgentCore Memory

Runtime Session を超えた長期記憶を追加する

### Tool / MCP

Athena や外部 API を AI Agent の Tool として利用する

### データ分析基盤

S3、Glue、Athena、Redshift と連携し、自然言語で販売データを分析できるようにする

---

## 19. まとめ

FastAPI は、HTTP Request を受信し、  
メソッドとパスに対応する処理を実行する API レイヤーとして利用する

```text
Client
  │
  │ HTTP Request
  ▼
FastAPI
  │
  ├── Request Validation
  ├── Routing
  ├── Repository Operation
  └── AgentCore Runtime Invoke
       │
       ▼
AgentCore Runtime
```

実装では、以下の役割を分離する

```text
main.py
└── HTTP Request / Response

models.py
└── データ構造・入力検証

repository.py
└── Session メタデータの CRUD

agentcore_client.py
└── AgentCore Runtime 連携
```

まず FastAPI 単体で CRUD API を完成させ、その後 AgentCore Runtime を接続する

この順序により、API 設計、HTTP メソッド、Status Code、冪等性を理解しながら、  
問題発生時の切り分けも行いやすくなる

---

## 補足（Session の管理構成）

本システムでは、  
**Session に関する情報を FastAPI と AgentCore Runtime が役割分担して管理する**

### 全体構成

```text
                 Session ID
                     │
                     ▼
           ┌───────────────────┐
           │    Client         │
           ├───────────────────┤
           │ Session ID を保持  │
           └─────────┬─────────┘
                     │
        HTTP Request │
                     ▼
           ┌───────────────────┐
           │     FastAPI       │
           └─────────┬─────────┘
                     │
      Session CRUD   │
                     ▼
      ┌──────────────────────────────┐
      │ Session Repository           │
      ├──────────────────────────────┤
      │ session_id                   │
      │ title                        │
      │ description                  │
      │ created_at                   │
      │ updated_at                   │
      └─────────────┬────────────────┘
                    │ session_id
                    ▼
      ┌──────────────────────────────┐
      │ AgentCore Runtime            │
      ├──────────────────────────────┤
      │ Conversation History         │
      │ Context                      │
      │ AI Session                   │
      └──────────────────────────────┘
```

---

### Client の役割

Client は **Session ID** を保持する

例えば、

```text
session_id = abc123
```

を保持しておくことで、

```http
POST /sessions/abc123/messages
```

のように、どの Session の会話を継続するかを FastAPI に伝える

Client は会話履歴を管理せず、Session ID の保持と API の呼び出しのみを担当する

---

### Session Repository の役割

Session Repository は、Session に関する**メタデータ**を管理する

```json
{
  "session_id": "abc123",
  "title": "営業相談",
  "description": "関東エリア",
  "created_at": "...",
  "updated_at": "..."
}
```

ここで管理するのは、

- Session ID
- タイトル
- 説明
- 作成日時
- 更新日時

などの情報であり、**AI との会話内容は保持しない**

Session Repository は、チャット一覧画面のような役割を担う

例えば、

```text
営業相談
関東エリア
```

という一覧を表示し、ユーザーが「どの会話だったか」を判別できるようにする

---

### AgentCore Runtime の役割

AgentCore Runtime は、Session ID ごとの会話履歴を管理する

例えば、

```text
User:
今月の売上は？

AI:
○○円です。

User:
前年比は？
```

のような Conversation History を保持している

そのため、

```text
前年比は？
```

だけ送信しても、

Runtime は「今月の売上」の続きであることを理解できる

---

### Session ID を中心とした役割分担

Session ID は、FastAPI と AgentCore Runtime を結び付けるキーとなる

```text
Client
   │
   │ session_id
   ▼
FastAPI
   │
   ├── Session Repository
   │       └── メタデータ
   │
   └── AgentCore Runtime
           └── 会話履歴
```

このように役割を分離することで、

- FastAPI は API と Session 情報を管理する
- AgentCore Runtime は AI の会話を管理する

という役割分離が実現できる

---

## 補足（GET と POST は同じ URL で作成できるか？）

REST API では、**HTTP メソッドと URL の組み合わせ** で実行する処理を判定する

例えば、以下のように **同じ URL** に対して GET と POST を定義することができる

```python
@app.get("/greeting")
def get_greeting():
    return {"message": "Hello!"}


@app.post("/greeting")
def post_greeting():
    return {"message": "Greeting created!"}
```

この場合、URL はどちらも

```text
http://127.0.0.1:8000/greeting
```

となるが、HTTP リクエストに含まれる **HTTP メソッド** によって  
FastAPI が実行する処理を切り替える

```text
GET  /greeting  ──▶ @app.get("/greeting")
POST /greeting  ──▶ @app.post("/greeting")
```

FastAPI は **「HTTP メソッド + URL」** を見てルーティングを行うため、  
同じ URL に複数の処理を定義できる

---

### ブラウザのアドレスバーからアクセスするとどうなる？

ブラウザで

```text
http://127.0.0.1:8000/greeting
```

と入力すると、ブラウザは **GET リクエスト** を送信する

そのため、

```python
@app.get("/greeting")
```

が実行される

一方、

```python
@app.post("/greeting")
```

を実行したい場合は、HTTP リクエストのメソッドを **POST** として送信する必要がある

例えば、

- Swagger UI
- curl
- Postman
- JavaScript（fetch API）
- Python（requests ライブラリ）

などから POST リクエストを送信する

---

### なぜこの設計なのか？

REST API では、  
**URL は「リソース（対象）」を表し、HTTP メソッドは「そのリソースに対して何をしたいか」を表す**

例えば Session を管理する API では、

| HTTP メソッド | URL | 意味 |
|--------------|-----|------|
| GET | `/sessions` | Session 一覧を取得する |
| POST | `/sessions` | 新しい Session を作成する |
| PUT | `/sessions/{id}` | Session 全体を更新する |
| PATCH | `/sessions/{id}` | Session の一部を更新する |
| DELETE | `/sessions/{id}` | Session を削除する |

このように **同じ URL に対して HTTP メソッドを使い分ける** ことで、  
役割が明確で分かりやすい REST API を設計できる

---
