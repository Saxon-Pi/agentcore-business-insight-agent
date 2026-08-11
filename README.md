<!-- omit in toc -->
# AgentCore Business Insight Agent

> **現在の進捗（2026/08/11）**
>
> ✅ AgentCore Runtime  
> ✅ FastAPI REST API  
> ✅ FastAPI × AgentCore Runtime  
> ✅ AgentCore Gateway  
> ⏳ AgentCore Observability（次回実装予定）  

---

Amazon Bedrock AgentCore を活用して、  
**スタースキーマ化された販売データを自然言語で分析する AI データ分析 Agent** を構築する

また、FastAPI による REST API や将来の Web フロントエンドを実装し、  
**AgentCore を組み込んだ AI Web アプリケーションを設計・開発・運用できること**を目指す

AgentCore の各機能を段階的に導入し、以下の内容を理解することを目的とする  

- 各機能が、どのような課題を解決するために存在するのか
- 導入した際に、どのようなメリットがあるのか
- 本番運用では、どのように活用されているのか

---

<!-- omit in toc -->
# 目次

- [システムの目的](#システムの目的)
- [システムアーキテクチャ](#システムアーキテクチャ)
- [利用予定の AgentCore 機能](#利用予定の-agentcore-機能)
- [データセット](#データセット)
- [ドキュメント](#ドキュメント)
- [開発ロードマップ](#開発ロードマップ)
  - [Phase 1：AgentCore Runtime](#phase-1agentcore-runtime)
  - [Phase 2：FastAPI REST API](#phase-2fastapi-rest-api)
  - [Phase 3：FastAPI × AgentCore Runtime](#phase-3fastapi--agentcore-runtime)
  - [Phase 4：AgentCore Gateway・分析 Tool](#phase-4agentcore-gateway分析-tool)
  - [Phase 5：Memory・認証・認可](#phase-5memory認証認可)
  - [Phase 6：分析・可視化](#phase-6分析可視化)
  - [Phase 7：運用・品質改善](#phase-7運用品質改善)
- [最終目標](#最終目標)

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

さらに、AI Agent を動かすだけではなく、

- REST API
- Session 管理
- AgentCore Runtime
- 将来的な Web フロントエンド連携

まで含めた AI Web アプリケーションのバックエンド設計も段階的に学習する

---

# システムアーキテクチャ

本システムの全体構成は以下となる

FastAPI を API Layer として利用し、REST API を通じて AgentCore Runtime を呼び出す  
Agent は Strands Agents を利用して Claude Sonnet や MCP Tool を実行し、  
将来的には AgentCore Gateway を経由して Athena 上の販売データを分析する  

また、現在は Swagger UI による動作確認を行っているが、  
将来的には React フロントエンドから利用できる構成を予定している  

![アーキテクチャ図](./docs/images/architecture.png)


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

[Microsoft Learn: AdventureWorks sample databases](https://learn.microsoft.com/en-us/sql/samples/adventureworks-install-configure?view=sql-server-ver17&utm_source=chatgpt.com)

将来的には以下で分析できる形式に変換し、  
AgentCore から自然言語で問い合わせを行う仕組みにする予定  

- Amazon S3
- AWS Glue Data Catalog
- Amazon Athena

---

# ドキュメント

本リポジトリでは、AgentCore の各機能や AI Web アプリケーションの構成をテーマに、  
実装手順だけでなく「なぜ必要なのか」「どのような仕組みなのか」を理解することを目的として、  
設計・実装・検証内容をドキュメントとしてまとめている  

| No. | ドキュメント | 内容 |
|---:|---|---|
| 00 | [システム全体像](docs/00_system_overview.md) | 最終的に構築する Business Insight Agent の目的と全体構成 |
| 01 | [AgentCore Runtime](docs/01_Runtime.md) | AgentCore Runtime の役割、特徴、アーキテクチャ |
| 02 | [AgentCore Runtime のデプロイ](docs/02_Runtime_Deploy.md) | Runtime のデプロイ構成、各ファイルの役割、Session ID の検証 |
| 03 | [システムアーキテクチャ](docs/03_System_Architecture.md) | FastAPI、Session Repository、AgentCore Runtime の役割とデータフロー |
| 04 | [REST API 設計](docs/04_API_Design.md) | HTTP メソッド、Request / Response、Status Code、安全性、冪等性 |
| 05 | [FastAPI](docs/05_FastAPI.md) | FastAPI による Session CRUD API の実装と Swagger UI による動作確認 |
| 06 | [FastAPI × AgentCore Runtime](docs/06_AgentCore_Integration.md) | AgentCore Runtime との連携、継続会話、セッション分離、例外処理 |
| 07 | [Athena Data Platform](docs/07_Athena_Data_Platform.md) | S3、Glue Data Catalog、Athena による販売データ分析基盤の構築と JOIN・集計クエリの検証 |
| 08 | [AgentCore Gateway & Tools](docs/08_AgentCore_Gateway.md) | AgentCore Gateway と MCP Tool の構築、Glue・Athena Tool の実装、Agent からの Tool 利用検証 |

---

# 開発ロードマップ

## Phase 1：AgentCore Runtime

- [x] AgentCore Runtime の役割を理解する
- [x] Runtime のアーキテクチャを理解する
- [x] 最小構成の AI Agent を作成する
- [x] Runtime を AWS にデプロイする
- [x] Runtime を Invoke する
- [x] Session ID を利用した継続会話を確認する

## Phase 2：FastAPI REST API

- [x] システム構成を設計する
- [x] REST API を設計する
- [x] FastAPI のローカル開発環境を構築する
- [x] Session Repository を実装する
- [x] Session CRUD API を実装する
- [x] GET / POST / PUT / PATCH / DELETE の使い分けを検証する
- [x] Swagger UI から正常系・異常系を確認する
- [x] API の安全性・冪等性を整理する

## Phase 3：FastAPI × AgentCore Runtime

- [x] AgentCore Runtime を呼び出す Client を実装する
- [x] `POST /sessions/{session_id}/messages` を実装する
- [x] FastAPI から AI Agent の回答を取得する
- [x] 同じ Session ID による継続会話を確認する
- [x] 異なる Session ID による会話の分離を確認する
- [x] AgentCore Runtime 呼び出し時の例外処理を実装する

## Phase 4：AgentCore Gateway・分析 Tool

- [x] AgentCore Gateway を導入する
- [x] MCP の仕組みを理解する
- [x] Athena 分析 Tool を実装する
- [x] AI Agent から販売データを取得する

## Phase 5：Memory・認証・認可

- [ ] AgentCore Memory を導入する
- [ ] ユーザーごとの分析設定を保持する
- [ ] Identity を導入する
- [ ] Policy により利用可能な Tool と操作を制御する

## Phase 6：分析・可視化

- [ ] Code Interpreter を導入する
- [ ] データ集計を実行する
- [ ] グラフを生成する
- [ ] 分析結果を可視化する

## Phase 7：運用・品質改善

- [ ] Observability を導入する
- [ ] Agent の実行状況と推論過程を可視化する
- [ ] Evaluations を導入する
- [ ] Agent の品質を継続的に評価・改善する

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
