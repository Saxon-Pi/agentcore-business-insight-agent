# AgentCore Business Insight Agent

Amazon Bedrock AgentCore を活用して、  
**スタースキーマ化された販売データを自然言語で分析する AI データ分析 Agent** を構築する

AgentCore の各機能を段階的に導入し、以下の内容を理解することを目的とする  

- 各機能が、どのような課題を解決するために存在するのか
- 導入した際に、どのようなメリットがあるのか
- 本番運用では、どのように活用されているのか

---

# システムの目的

従来の BI ダッシュボードでは、  
人がディメンションを選択しながら売上や利益の分析を行なっているのに対し、

本システムでは、

> 「売上が落ちた原因は？」
>
> 「利益率が悪化している商品カテゴリは？」
>
> 「前年比で最も成長した地域は？」

といった自然言語による質問に対して、  
AI Agent がデータを分析し、経営インサイトを返すシステムを構築する  

また、単なるチャットボットではなく、  
Amazon Bedrock AgentCore の主要機能を一通り活用し、  
**本番運用を意識した AI Agent** の開発を目指す

---

# 利用予定の AgentCore 機能

| 機能 | 目的 |
|------|------|
| Runtime | Agent の実行基盤 |
| Gateway | Athena や各種 API を MCP Tool として公開 |
| Memory | 会話履歴・ユーザー設定の保持 |
| Identity | ユーザーごとの認証・認可 |
| Policy | Agent が利用できるツールや操作を制御 |
| Code Interpreter | データ分析・集計・グラフ生成 |
| Observability | Agent の実行状況・推論過程を可視化 |
| Evaluations | Agent の品質を継続的に評価 |

---

# データセット

分析対象には Microsoft が公開している **AdventureWorks Data Warehouse** を利用する  

AdventureWorksDW は販売データを題材としたサンプルデータウェアハウスであり、  
ファクトテーブルとディメンションテーブルから構成されたスタースキーマを採用している  

[oai_citation:0‡Microsoft Learn](https://learn.microsoft.com/en-us/sql/samples/adventureworks-install-configure?view=sql-server-ver17&utm_source=chatgpt.com)

将来的には以下で分析できる形式に変換し、  
AgentCore から自然言語で問い合わせを行う仕組みにする予定  

- Amazon S3
- AWS Glue Data Catalog
- Amazon Athena

---

# 開発ロードマップ

## Phase 1

- AgentCore Runtime
- 最小構成の AI Agent

## Phase 2

- AgentCore Gateway
- Athena 分析 Tool
- MCP の理解

## Phase 3

- AgentCore Memory
- 継続会話
- ユーザーごとの分析設定

## Phase 4

- Identity
- Policy
- 安全なデータアクセス

## Phase 5

- Code Interpreter
- グラフ生成
- データ可視化

## Phase 6

- Observability
- Evaluations
- Agent の品質改善

---

# 最終目標

AgentCore の主要機能と、以下の要素を一通り理解し、  
**実運用を意識した AI システム** を構築することを目標とする  

- AI Agent の設計
- Tool 利用
- Memory
- Security
- Observability
- Evaluation

---
