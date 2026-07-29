# AgentCore Deployでハマったこと

## 1. agent/pyproject.toml が必要

...

## 2. AgentCore CLI が古いと Cloud Assembly Schema mismatch が発生

### 症状

Cloud assembly schema version mismatch

### 原因

AgentCore CLI 0.13.0 が古い CDK Toolkit を内蔵していた

### 対応

- Node.js 20 に切り替え
- `@aws/agentcore` を 0.25.0 へ更新
- `hash -r` を実行して PATH キャッシュをクリア
