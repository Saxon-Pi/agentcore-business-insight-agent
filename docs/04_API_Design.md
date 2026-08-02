<!-- omit in toc -->
# 04 API Design

FastAPI で構築する AI Agent REST API の仕様を定義する

本ドキュメントでは、  
各 API の役割、HTTP メソッドの採用理由、Request / Response、Status Code、安全性、冪等性を整理する

- [1. API 設計の目的](#1-api-設計の目的)
- [2. 設計方針](#2-設計方針)
- [3. リソース設計](#3-リソース設計)
- [4. API 一覧](#4-api-一覧)
- [5. HTTP メソッドの性質](#5-http-メソッドの性質)
- [6. GET /greeting](#6-get-greeting)
- [7. POST /sessions](#7-post-sessions)
- [8. GET /sessions](#8-get-sessions)
- [9. GET /sessions/{session\_id}](#9-get-sessionssession_id)
- [10. PUT /sessions/{session\_id}](#10-put-sessionssession_id)
- [11. PATCH /sessions/{session\_id}](#11-patch-sessionssession_id)
- [12. DELETE /sessions/{session\_id}](#12-delete-sessionssession_id)
- [13. POST /sessions/{session\_id}/messages](#13-post-sessionssession_idmessages)
- [14. Status Code の使い分け](#14-status-code-の使い分け)
- [15. エラーレスポンス](#15-エラーレスポンス)
- [16. Session 管理](#16-session-管理)
- [17. MVP におけるデータ保持](#17-mvp-におけるデータ保持)
- [18. その他のメソッド（HEAD・OPTIONS・CONNECT・TRACE）](#18-その他のメソッドheadoptionsconnecttrace)
- [19. まとめ](#19-まとめ)
- [補足（GET と POST の違いについて）](#補足get-と-post-の違いについて)

---

## 1. API 設計の目的

本 API は、AI Agent を組み込んだアプリケーションを題材として、以下を実践的に理解することを目的とする

- HTTP メソッドの役割と使い分け
- URI によるリソース表現
- Request / Response の設計
- HTTP Status Code の使い分け
- 安全性（Safe）
- 冪等性（Idempotent）
- ステートレスな API 設計
- AgentCore Runtime との連携

単に API を動かすだけではなく、  
各設計について「なぜこの HTTP メソッドを採用したのか」を説明できる状態を目指す

---

## 2. 設計方針

- URI には原則として名詞を使用する
- 1つの API に1つの役割を持たせる
- データ取得には `GET` を使用する
- リソース作成・処理実行には `POST` を使用する
- リソース全体の置換には `PUT` を使用する
- リソースの部分更新には `PATCH` を使用する
- リソース削除には `DELETE` を使用する
- FastAPI は会話状態を保持しない
- クライアントが Session ID を保持し、Request のたびに送信する
- 会話の継続は AgentCore Runtime の Session 機能を利用する
- 必要最低限の機能の MVP とし、永続データベースは導入しない

---

## 3. リソース設計

### Session

AI Agent との会話単位を表す

```json
{
  "session_id": "session-001",
  "title": "営業戦略の相談",
  "description": "関東地域の販売戦略について相談する",
  "created_at": "2026-08-01T09:00:00+09:00",
  "updated_at": "2026-08-01T09:00:00+09:00"
}
```

### Message

Session 内で AI Agent に送信するメッセージを表す

```json
{
  "message": "関東で売れている商品を教えてください"
}
```

MVP では Message 自体をデータベースへ保存せず、  
AgentCore Runtime に Prompt と Session ID を渡して応答を取得する

---

## 4. API 一覧

| Method | Endpoint | 役割 |
|---|---|---|
| GET | `/greeting` | API の疎通確認用メッセージを取得する |
| POST | `/sessions` | Session を新規作成する |
| GET | `/sessions` | Session 一覧を取得する |
| GET | `/sessions/{session_id}` | 指定した Session を取得する |
| PUT | `/sessions/{session_id}` | Session の変更可能な情報を全置換する |
| PATCH | `/sessions/{session_id}` | Session の一部情報を更新する |
| DELETE | `/sessions/{session_id}` | Session を削除する |
| POST | `/sessions/{session_id}/messages` | Session にメッセージを追加し、AI Agent の回答を取得する |

### `/chat` ではなく `/sessions/{session_id}/messages` とする理由

`/chat` は処理名を表す URI であり、動詞に近い

一方、`/sessions/{session_id}/messages` は「特定 Session の Message リソース」を表現できる

```text
POST /sessions/{session_id}/messages
```

は、特定 Session に新しい Message を追加する操作として解釈できるため、  
リソース指向の API 設計として自然である

---

## 5. HTTP メソッドの性質

### 安全性（Safe）

Request を実行しても、サーバー上のリソース状態を変更しない性質

### 冪等性（Idempotent）

同じ Request を1回実行しても複数回実行しても、サーバー上の最終状態が同じになる性質

| Method | 主な用途 | Safe | Idempotent | 今回の例 |
|---|---|:---:|:---:|---|
| GET | 取得 | Yes | Yes | Session の取得 |
| POST | 作成・処理実行 | No | No | Session 作成、AI Agent 呼び出し |
| PUT | 全置換 | No | Yes | Session 情報の全置換 |
| PATCH | 部分更新 | No | 仕様次第 | Session タイトルの部分更新 |
| DELETE | 削除 | No | Yes | Session の削除 |

### PATCH の冪等性

HTTP の仕様上、`PATCH` は必ずしも冪等ではない

ただし、本 API のように値を加算するのではなく、  
指定値で置き換える実装であれば、同じ Request を繰り返しても最終状態は同じになる

```json
{
  "title": "営業会議"
}
```

### DELETE の冪等性

1回目の DELETE ではリソースが削除され、2回目は `404 Not Found` になる可能性がある

Response の Status Code は異なっても、  
「対象リソースが存在しない」という最終状態は同じであるため、DELETE は冪等とされる

---

## 6. GET /greeting

### 目的

API が起動していることを確認するため、固定メッセージを返す

### Request

```http
GET /greeting
```

### Response

```http
200 OK
Content-Type: application/json
```

```json
{
  "message": "Hello!"
}
```

### GET を採用する理由

- データ取得のみを行う
- サーバー上の状態を変更しない
- Request Body を必要としない
- 安全かつ冪等である

---

## 7. POST /sessions

### 目的

新しい Session を作成する

### Request

```http
POST /sessions
Content-Type: application/json
```

```json
{
  "title": "営業戦略の相談",
  "description": "関東地域の販売戦略について相談する"
}
```

### Response

```http
201 Created
Content-Type: application/json
Location: /sessions/session-001
```

```json
{
  "session_id": "session-001",
  "title": "営業戦略の相談",
  "description": "関東地域の販売戦略について相談する",
  "created_at": "2026-08-01T09:00:00+09:00",
  "updated_at": "2026-08-01T09:00:00+09:00"
}
```

### POST を採用する理由

- 新しい Session リソースを作成する
- `session_id` はサーバー側で生成する
- 同じ Request を複数回実行すると、複数の Session が作成される可能性がある
- 非冪等な操作である

---

## 8. GET /sessions

### 目的

作成済みの Session 一覧を取得する

### Response

```json
{
  "items": [
    {
      "session_id": "session-001",
      "title": "営業戦略の相談",
      "description": "関東地域の販売戦略について相談する",
      "created_at": "2026-08-01T09:00:00+09:00",
      "updated_at": "2026-08-01T09:00:00+09:00"
    }
  ],
  "count": 1
}
```

Session が存在しない場合も `200 OK` を返し、`items` を空配列とする

### GET を採用する理由

- Session 一覧を取得するだけである
- サーバー上の状態を変更しない
- 安全かつ冪等である

---

## 9. GET /sessions/{session_id}

### 目的

指定された Session を取得する

### Request

```http
GET /sessions/session-001
```

### Response

```json
{
  "session_id": "session-001",
  "title": "営業戦略の相談",
  "description": "関東地域の販売戦略について相談する",
  "created_at": "2026-08-01T09:00:00+09:00",
  "updated_at": "2026-08-01T09:00:00+09:00"
}
```

対象が存在しない場合は `404 Not Found` を返す

---

## 10. PUT /sessions/{session_id}

### 目的

Session の変更可能な情報を全置換する

`session_id`、`created_at` はサーバー管理項目のため変更しない

### Request

```http
PUT /sessions/session-001
Content-Type: application/json
```

```json
{
  "title": "関東エリア営業戦略",
  "description": "関東エリアの売上改善施策を検討する"
}
```

`title` と `description` の両方を必須とする

### PUT を採用する理由

- Session の変更可能な表現全体を置き換える
- 更新対象フィールドをすべて Request Body に含める
- 同じ Request を複数回実行しても最終状態は同じになる
- 冪等な操作である

---

## 11. PATCH /sessions/{session_id}

### 目的

Session の一部情報を更新する

### Request

```http
PATCH /sessions/session-001
Content-Type: application/json
```

```json
{
  "title": "関東エリア営業戦略 2026"
}
```

`title` または `description` の少なくとも一方を指定する

### PATCH を採用する理由

- Session の一部項目だけを変更する
- 更新しない項目を Request Body に含める必要がない
- PUT より小さな Request で部分更新できる

### 本 API における冪等性

本 API は指定された値で置き換える実装とするため、  
同じ PATCH Request を複数回実行しても最終状態は同じになる

ただし、PATCH メソッド自体が常に冪等であるとは限らない

---

## 12. DELETE /sessions/{session_id}

### 目的

指定された Session を削除する

### Request

```http
DELETE /sessions/session-001
```

### Response

```http
204 No Content
```

### DELETE を採用する理由

- 指定された Session リソースを削除する
- 削除後の最終状態は「Session が存在しない」となる
- 同じ Request を複数回実行しても、リソースが存在しない最終状態は変わらない
- 冪等な操作である

### AgentCore Runtime Session との関係

MVP の `DELETE /sessions/{session_id}` は、FastAPI が管理する Session メタデータを削除する

AgentCore Runtime 上の実行中 Session を強制終了する API ではない

---

## 13. POST /sessions/{session_id}/messages

### 目的

指定 Session にユーザーの Message を追加し、AgentCore Runtime から AI Agent の回答を取得する

### Request

```http
POST /sessions/session-001/messages
Content-Type: application/json
```

```json
{
  "message": "関東で売れている商品を教えてください"
}
```

URL の `session_id` を AgentCore Runtime の `runtimeSessionId` として利用する

### Response

```json
{
  "session_id": "session-001",
  "message": "関東で売れている商品を教えてください",
  "answer": "現在は販売データ取得機能が未実装です。"
}
```

### POST を採用する理由

- Session に新しい Message を追加する操作として扱う
- Request Body にユーザーの Message を含める
- AgentCore Runtime と Claude の推論処理を実行する
- 同じ Request でも生成回答や会話状態が変化する可能性がある
- 非冪等な操作である

### GET を使用しない理由

- Prompt を URL Query Parameter に含めるべきではない
- Prompt がブラウザ履歴、アクセスログ、キャッシュに残る可能性がある
- AI 推論という処理を実行する
- Request Body を利用したい
- GET は安全な取得操作として設計すべきである

---

## 14. Status Code の使い分け

| Status Code | 用途 |
|---|---|
| `200 OK` | 取得・更新・AI 応答が正常に完了した |
| `201 Created` | Session の作成に成功した |
| `204 No Content` | Session の削除に成功し、返却 Body がない |
| `400 Bad Request` | JSON 形式は正しいが、業務上不正な Request である |
| `404 Not Found` | 指定された Session が存在しない |
| `422 Unprocessable Entity` | FastAPI / Pydantic の入力検証に失敗した |
| `500 Internal Server Error` | FastAPI 内部で予期しないエラーが発生した |
| `502 Bad Gateway` | AgentCore Runtime など、上流サービスの呼び出しに失敗した |
| `504 Gateway Timeout` | AgentCore Runtime の応答がタイムアウトした |

---

## 15. エラーレスポンス

```json
{
  "error": {
    "code": "SESSION_NOT_FOUND",
    "message": "指定された Session は存在しません。"
  }
}
```

| Error Code | Status Code | 説明 |
|---|---:|---|
| `SESSION_NOT_FOUND` | 404 | 指定 Session が存在しない |
| `INVALID_SESSION_UPDATE` | 400 | 更新内容が不正 |
| `AGENTCORE_INVOCATION_FAILED` | 502 | AgentCore Runtime 呼び出し失敗 |
| `AGENTCORE_TIMEOUT` | 504 | AgentCore Runtime がタイムアウト |
| `INTERNAL_SERVER_ERROR` | 500 | 予期しない内部エラー |

---

## 16. Session 管理

### クライアント

- Session 作成 API を呼び出す
- 返却された `session_id` を保持する
- Message 送信時に URL Path として `session_id` を送信する

### FastAPI

- `session_id` に対応する Session メタデータが存在するか確認する
- `session_id` を AgentCore Runtime の `runtimeSessionId` として渡す
- 会話履歴自体は保持しない

### AgentCore Runtime

- 同一 `runtimeSessionId` の Request を同じ会話として処理する
- 異なる `runtimeSessionId` の Request を別会話として処理する

---

## 17. MVP におけるデータ保持

本フェーズでは、Session メタデータを FastAPI プロセス内のメモリで管理する

### メリット

- データベース構築が不要
- HTTP メソッドと API 設計の学習に集中できる
- 短期間で実装を完了しやすい

### 制約

- FastAPI を再起動すると Session メタデータが消える
- 複数プロセス・複数サーバー間でデータを共有できない
- 本番運用には適さない

将来的には DynamoDB などへ置き換える

---

## 18. その他のメソッド（HEAD・OPTIONS・CONNECT・TRACE）

### HEAD

GET と同じ Header を取得し、Response Body は返さない

今回の MVP では明示的に実装しない

### OPTIONS

対象 URI で利用可能な HTTP メソッドや通信条件を確認する

ブラウザの CORS Preflight Request で利用される

### CONNECT

主に Proxy Server が TCP Tunnel を確立するために利用する

通常の REST API では使用しない

### TRACE

Request が中継経路でどのように処理されたかを確認する診断用メソッド

セキュリティ上の理由から無効化されることも多く、通常の REST API では使用しない

### 今回の学習対象

- GET
- POST
- PUT
- PATCH
- DELETE

HEAD と OPTIONS は役割を理解し、CONNECT と TRACE は用途を把握するに留める

---

## 19. まとめ

本 API では、Session を中心となるリソースとして設計し、HTTP メソッドを以下のように使い分ける

```text
GET
└── Session を取得する

POST
├── Session を作成する
└── Message を追加して AI 推論を実行する

PUT
└── Session 情報を全置換する

PATCH
└── Session 情報を部分更新する

DELETE
└── Session を削除する
```

重要なのは、メソッド名を暗記することではなく、  
操作対象となるリソースと処理の性質から適切なメソッドを選択することである

また、安全性、冪等性、ステートレス性を合わせて理解することで、  
各 HTTP メソッドの役割をより正確に説明できる

次のドキュメント `05_FastAPI.md` では、本設計を FastAPI でどのように実装するかを整理する

---

## 補足（GET と POST の違いについて）

GET と POST はどちらもサーバーへ Request を送り、Response を取得する HTTP メソッドである

しかし、目的や設計思想は大きく異なる

| 項目 | GET | POST |
|------|-----|------|
| 主な用途 | リソースの取得 | リソースの作成・処理実行 |
| Safe | Yes | No |
| Idempotent | Yes | No |
| Request Body | 基本的に使用しない | 使用する |
| URL にデータを含める | Yes（Path・Query Parameter） | No（Request Body を利用） |
| ブックマーク | 可能 | 不可 |
| キャッシュ | される場合がある | 基本的にされない |
| AI Agent API | × | ○ |

---

### GET の特徴

GET は、既存リソースを取得するための HTTP メソッドである

```http
GET /sessions
```

```http
GET /sessions/session-001
```

GET はサーバー上の状態を変更しないため、安全（Safe）かつ冪等（Idempotent）である

また、検索条件などは URL の Query Parameter として表現する

```http
GET /products?category=book&page=2
```

---

### POST の特徴

POST は、新しいリソースの作成やサーバー側で何らかの処理を実行するための HTTP メソッドである

```http
POST /sessions
```

```http
POST /sessions/{session_id}/messages
```

POST では Request Body を利用できるため、複雑なデータを送信しやすい

```json
{
  "message": "売上データを分析してください"
}
```

また、同じ Request を複数回送信すると新しいリソースが作成されたり、  
AI Agent の会話履歴が増えたりするため、POST は非冪等である

---

### POST は「安全」ではなく「秘匿」でもない

POST は Request Body を利用するため、送信内容は URL には表示されないが、  
「POST だから安全」というわけではない

Request Body は API Gateway や Web サーバーのログ、デバッグログなどへ記録される可能性がある

そのため、ユーザー名やパスワードなどの機密情報を送信する場合は、  
HTTPS により通信を暗号化することが重要である

つまり、

- **GET は URL にデータを含める**
- **POST は Request Body にデータを含める**
- **通信内容を保護するのは HTTPS の役割**

という点を理解しておく必要がある

---

### AI Agent API で POST を利用する理由

AI Agent への問い合わせは、単なるデータ取得ではない

- Prompt を送信する
- AI 推論を実行する
- 会話履歴が更新される
- Response が毎回変化する可能性がある

そのため、

```http
POST /sessions/{session_id}/messages
```

を採用している

GET は「既存リソースの取得」、POST は「処理を実行する」という役割の違いを意識して設計している

---
