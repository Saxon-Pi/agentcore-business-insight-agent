<!-- omit in toc -->
# 02 AgentCore Runtime デプロイと構成

AgentCore Runtime を AWS 上へデプロイし、Runtime の内部構成や各ファイルの役割を理解する

- [1. 全体構成](#1-全体構成)
- [2. デプロイの流れ](#2-デプロイの流れ)
- [3. Invoke の流れ](#3-invoke-の流れ)
- [4. ディレクトリ構成](#4-ディレクトリ構成)
- [5. 各ファイルの役割](#5-各ファイルの役割)
  - [runtime.py](#runtimepy)
  - [agent\_factory.py](#agent_factorypy)
  - [prompt.py](#promptpy)
  - [pyproject.toml](#pyprojecttoml)
  - [agentcore.json](#agentcorejson)
  - [aws-targets.json](#aws-targetsjson)
  - [cdk-stack.ts](#cdk-stackts)
  - [package.json](#packagejson)
- [6. デプロイ後に作成される AWS リソース](#6-デプロイ後に作成される-aws-リソース)
- [7. Session の仕組み](#7-session-の仕組み)
- [8. 今回学んだこと](#8-今回学んだこと)
- [補足](#補足)
  - [各ファイルを利用するコンポーネント](#各ファイルを利用するコンポーネント)

---

# 1. 全体構成

```text
────────────── ローカル環境 ──────────────

           agentcore deploy
                    │
                    ▼
            agentcore.json
                    │
                    ▼
         CDK (cdk-stack.ts)
                    │
                    ▼
         CloudFormation Template
                    │
                    ▼
────────────────── AWS ─────────────────

            CloudFormation
                    │
                    ▼
         AgentCore Runtime
                    │
                    ▼
             runtime.py
                    │
                    ▼
          agent_factory.py
                    │
                    ▼
              prompt.py
                    │
                    ▼
          Amazon Bedrock Claude
```

AgentCore CLI は Runtime を直接作成しているわけではなく、  
CloudFormation を利用して Runtime をデプロイし、  
その Runtime 上で Python アプリケーションが実行される  

---

# 2. デプロイの流れ

```text
agentcore deploy
        │
        ▼
プロジェクト構成チェック
        │
        ▼
Python / CDK の依存関係チェック
        │
        ▼
TypeScript Build
        │
        ▼
CloudFormation テンプレート生成
        │
        ▼
CloudFormation Stack 作成
        │
        ▼
AgentCore Runtime 作成
        │
        ▼
デプロイ完了
```

デプロイが完了すると、AWS コンソール上で以下を確認できる

- CloudFormation Stack
- AgentCore Runtime
- Runtime Endpoint
- CloudWatch Observability

![AgentCore Runtime](./images/02-00_runtime.png)

---

# 3. Invoke の流れ

```text
agentcore invoke
        │
        ▼
AgentCore Runtime Endpoint
        │
        ▼
runtime.py
        │
        ▼
agent_factory.py
        │
        ▼
prompt.py
        │
        ▼
LLM (Claude)
        │
        ▼
Agent 応答
```

`agentcore invoke` は Runtime Endpoint にリクエストを送信する  

Runtime 起動時に `runtime.py` が実行され、その中で Agent が生成される

Agent 作成時に `prompt.py` の System Prompt が読み込まれるため、  
Prompt を変更すると Agent の振る舞いも変化する  

---

# 4. ディレクトリ構成

```text
agentcore-business-insight-agent/

├── agent/
│   ├── runtime.py
│   ├── agent_factory.py
│   ├── prompt.py
│   ├── pyproject.toml
│   └── README.md
│
├── agentcore/
│   ├── agentcore.json
│   ├── aws-targets.json
│   │
│   └── cdk/
│       ├── package.json
│       ├── tsconfig.json
│       ├── bin/
│       └── lib/
│
├── docs/
└── README.md
```

---

# 5. 各ファイルの役割

## runtime.py

AgentCore Runtime のエントリポイント

Runtime が起動すると最初に実行され、  
Agent を生成し、リクエストを受け付ける  

---

## agent_factory.py

以下の要素を定義し、Agent 生成処理を実行する

- Model ID
- Tool
- System Prompt
- その他設定

Agent の初期化処理を runtime.py から分離することで役割を明確にしている

---

## prompt.py

Agent に渡す System Prompt を管理する

今回は営業分析 AI として

- 役割
- 出力形式
- 回答方針

などを定義しており、  
Prompt を修正すると Runtime の応答内容も変更される

---

## pyproject.toml

Python プロジェクト定義

AgentCore Runtime は Python プロジェクトとしてデプロイされるため、このファイルが必須となる

主に以下の要素を管理する

- Python バージョン
- Python ライブラリ
- パッケージ情報

---

## agentcore.json

AgentCore プロジェクト定義

例えば、以下の要素を定義する

- Runtime 名
- Entrypoint
- Runtime Version
- etc...

AgentCore CLI はこのファイルを参照して Runtime をデプロイする

---

## aws-targets.json

デプロイ先 AWS アカウントを管理する

例えば、以下の要素を保持する

- AWS Account
- Region
- etc...

---

## cdk-stack.ts

CloudFormation を定義する CDK スタック

AgentCore Runtime を AWS 上へ作成するための Infrastructure as Code (IaC)

`agentcore deploy` 実行時は、この CDK から CloudFormation テンプレートが生成される

---

## package.json

CDK プロジェクトの依存ライブラリを管理する

AgentCore CLI が対応バージョンへ自動更新してくれる

---

# 6. デプロイ後に作成される AWS リソース

AgentCore Runtime をデプロイすると、主に以下が作成される

```text
CloudFormation Stack
        │
        ▼
AgentCore Runtime
        │
        ▼
Runtime Endpoint
        │
        ▼
CloudWatch Observability
```

CloudFormation が Runtime のライフサイクルを管理するため、更新・削除も Stack 経由で行われる

---

# 7. Session の仕組み

AgentCore Runtime は `runtimeSessionId` ごとに会話履歴を管理する

同じ Session ID を指定した場合は過去の会話履歴を引き継ぎ、  
異なる Session ID を指定した場合は新しい会話として扱われる

以下の検証を実施した

- Session ID = `...9abc`（画面左）
  - 会話の中でユーザ名を伝える
  - 後続の質問で名前を回答できる

- Session ID = `...9xyz`（画面中央）
  - 新しい Session として開始
  - 名前を知らないため回答できない

- 別ターミナルから Session ID = `...9abc`（画面右）
  - 同じ Session として扱われる
  - 名前を回答できる

![セッション検証](./images/02-01_session.png)

---

# 8. 今回学んだこと

AgentCore Runtime は Python アプリケーションを AWS 上で実行するためのマネージド Runtime である

AgentCore CLI は Runtime を直接作成するのではなく、  
CloudFormation を利用して Runtime をデプロイする

また Runtime 起動時には

```
runtime.py
    ↓
agent_factory.py
    ↓
prompt.py
```

という流れで Agent が生成される

そのため Prompt を変更すると Runtime の応答内容も変化する

AgentCore を理解する上では、

- Runtime
- Agent
- Prompt
- CDK
- CloudFormation

それぞれの役割を分けて考えることが重要である

---

Session はターミナルや CLI プロセスではなく、  
`runtimeSessionId` によって識別される

そのため、

- 同じ Session ID
  - 会話履歴を共有する
- 異なる Session ID

  - 新しい会話として開始される

という動作になる

Web アプリケーションでは、ユーザーごとに Session ID を管理することで、  
会話履歴を保持したチャット機能を実現できる

---

# 補足

## 各ファイルを利用するコンポーネント

AgentCore プロジェクトでは、それぞれのファイルを利用する主体が異なる

```
AgentCore CLI
    │
    ├── agentcore.json
    ├── aws-targets.json
    └── agentcore/cdk/

CloudFormation
    │
    └── AgentCore Runtime

AgentCore Runtime
    │
    ├── runtime.py
    ├── agent_factory.py
    └── prompt.py

Python
    │
    └── pyproject.toml
```

| コンポーネント | 利用するファイル | 説明 |
| --- | --- | --- |
| AgentCore CLI | agentcore.json | AgentCore プロジェクトの設定を読み込み、Runtime 名やエントリポイントを取得する | 
| | aws-targets.json | デプロイ先の AWS アカウント・リージョンを決定する |
| | agentcore/cdk/ | CDK を実行して CloudFormation テンプレートを生成・デプロイする | 
| CloudFormation | cdk-stack.ts（CDKから生成） | CDK が生成したテンプレートを基に AWS リソース（AgentCore Runtime など）を作成・更新する | 
| AgentCore Runtime | runtime.py | Runtime 起動時のエントリポイント（最初に実行される） | 
| | agent_factory.py | Claude や Tool などを組み合わせて Agent を生成する | 
| | prompt.py | Claude に渡す System Prompt を定義する | 
| Python | pyproject.toml | Python プロジェクトの定義ファイル。依存ライブラリや Python バージョンを管理し、Runtime の実行環境を構築する |

---
