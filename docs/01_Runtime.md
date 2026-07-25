<!-- omit in toc -->
# AgentCore Runtime を理解する

Amazon Bedrock AgentCore Runtime の役割を理解し、  
最小構成の AI Agent をローカルで実行する  

- [1. AgentCore Runtime とは](#1-agentcore-runtime-とは)
- [2. Runtime の役割](#2-runtime-の役割)
- [3. Runtime のアーキテクチャ](#3-runtime-のアーキテクチャ)
- [4. Runtime を実装する](#4-runtime-を実装する)
- [5. ローカルで起動する](#5-ローカルで起動する)
- [6. 動作確認](#6-動作確認)
  - [ヘルスチェック](#ヘルスチェック)
  - [Agent 呼び出し](#agent-呼び出し)
- [7. 学んだこと](#7-学んだこと)

---

# 1. AgentCore Runtime とは

Amazon Bedrock AgentCore Runtime は、  
AI Agent を HTTP API として実行するための実行環境である  

ローカルでは HTTP サーバーとして動作し、  
AWS へデプロイするとマネージドな Runtime として実行できる  

---

# 2. Runtime の役割

CLI 版では Agent を直接呼び出していた

```text
User
  │
  ▼
main.py
  │
  ▼
Agent
  │
  ▼
Claude
```

Runtime を利用すると、HTTP リクエストを受け付ける構成になる

```text
HTTP Request
      │
      ▼
AgentCore Runtime
      │
      ▼
@app.entrypoint
      │
      ▼
Agent
      │
      ▼
Claude
```

Runtime 自体は AI の推論を行わず、  
HTTP リクエストを受け取り、Agent を呼び出し、  
結果を HTTP レスポンスとして返却することが役割である

---

# 3. Runtime のアーキテクチャ

今回作成した Runtime の構成は以下の通り

```text
User
  │
HTTP
  │
  ▼
Runtime
  │
  ▼
runtime.py
  │
  ▼
create_agent()
  │
  ▼
Strands Agent
  │
  ▼
Claude Sonnet
```

### runtime.py の役割

- HTTP リクエスト受付
- payload の取得
- Agent の呼び出し
- レスポンス整形
- HTTP レスポンス返却

### agent_factory.py の役割

- Agent の生成
- Model 設定
- System Prompt 設定

役割を分離することで、Runtime と Agent を独立して管理できる

---

# 4. Runtime を実装する

最小構成では、

- BedrockAgentCoreApp
- @app.entrypoint
- create_agent()

のみで Runtime を構築できる

Agent は Runtime 起動時に一度だけ生成し、HTTP リクエスト毎に再利用する

---

# 5. ローカルで起動する

Runtime を起動する

```bash
python agent/runtime.py
```

起動後、Runtime は HTTP リクエスト待ち状態になる

---

# 6. 動作確認

## ヘルスチェック

```bash
curl http://localhost:8080/ping
```

結果

```json
{
    "status": "Healthy"
}
```

---

## Agent 呼び出し

```bash
curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{
    "prompt":"こんにちは"
}'
```

Runtime は payload を受け取り、

```python
{
    "prompt": "こんにちは"
}
```

Agent を呼び出して、LLM の回答を返却する

---

# 7. 学んだこと

- Runtime は HTTP サーバーとして動作する
- Runtime は AI を実行するのではなく Agent を実行する
- @app.entrypoint が HTTP の入口になる
- payload から prompt を取得して Agent を呼び出す
- Agent は Runtime 起動時に一度だけ生成される
- ローカル Runtime では Session 機能は利用していない
- Runtime を再起動すると Agent の会話履歴は失われる
- Session と Memory は別の機能である

---
