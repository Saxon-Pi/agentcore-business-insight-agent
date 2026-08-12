<!-- omit in toc -->
# 08 AgentCore Gateway

<!-- omit in toc -->
## 目次

- [1. 概要](#1-概要)
- [2. アーキテクチャ](#2-アーキテクチャ)
- [3. Tools](#3-tools)
- [4. Tool Schema](#4-tool-schema)
- [5. AgentCore Gateway](#5-agentcore-gateway)
- [6. Runtime から Gateway への接続](#6-runtime-から-gateway-への接続)
- [7. MCP Tool の取得確認](#7-mcp-tool-の取得確認)
- [8. E2E 検証](#8-e2e-検証)
- [9. トラブルシューティング](#9-トラブルシューティング)
- [10. まとめ](#10-まとめ)
- [11. 今後やること](#11-今後やること)

---

## 1. 概要

[前章](./07_Athena_Data_Platform.md) では、Amazon S3、AWS Glue Data Catalog、Amazon Athena を利用し、  
Business Insight Agent が分析するためのデータ分析基盤を構築した

本章では、Agent が自然言語による依頼をもとに販売データを分析できるように、  
Amazon Bedrock AgentCore Gateway を利用して以下の Tool を接続する

- `list_database_tables`
- `get_database_schemas`
- `query_athena`

最終的な処理の流れは以下となる

```text
Natural Language
        │
        ▼
AgentCore Runtime
        │
        │ MCP
        ▼
AgentCore Gateway
        │
        ├── list_database_tables
        ├── get_database_schemas
        └── query_athena
                │
                ▼
        Glue Data Catalog / Athena
```

Agent 自身が Glue や Athena API を直接操作するのではなく、  
Agent は必要な Tool を選択し、実際のデータアクセス処理は Lambda が担当する

これにより、

- Agent の推論
- データ構造の取得
- SQL 実行

という役割を分離できる

---

## 2. アーキテクチャ

今回追加する要素は以下となる

| Component | Role |
| --- | --- |
| AgentCore Runtime | Strands Agent の実行 |
| AgentCore Gateway | Runtime と Tool の接続 |
| MCP | Runtime から Gateway の Tool を利用するためのプロトコル |
| ListDatabaseTablesTarget | Glue からテーブル一覧を取得する Tool |
| GetDatabaseSchemasTarget | Glue から複数テーブルのスキーマを取得する Tool |
| AthenaQueryTarget | Athena に SELECT SQL を実行する Tool |
| AWS Glue Data Catalog | Table / Column / Data Type のメタデータ管理 |
| Amazon Athena | S3 上の販売データを分析 |

全体の関係は以下となる

```text
┌─────────────────────┐
│ AgentCore Runtime   │
│                     │
│ Strands Agent       │
└──────────┬──────────┘
           │
           │ MCP
           ▼
┌─────────────────────────────┐
│ AgentCore Gateway           │
│                             │
│ BusinessInsightGateway      │
│                             │
│ ├─ list_database_tables     │
│ ├─ get_database_schemas     │
│ └─ query_athena             │
└─────────────┬───────────────┘
              │
       ┌──────┴───────┐
       ▼              ▼
Glue Data Catalog   Amazon Athena
```

---

## 3. Tools

今回の分析フローでは、Agent が以下の順番で Tool を利用する

```text
1. list_database_tables
        ↓
2. get_database_schemas
        ↓
3. query_athena
```

### 3.1 list_database_tables

`list_database_tables` は、  
指定した Glue Data Catalog Database に存在するテーブル一覧を取得する Tool である

入力例

```json
{
  "database_name": "business_insight"
}
```

Lambda では Glue の `get_tables()` を利用する

```python
response = glue.get_tables(
    DatabaseName=database_name,
)
```

実行結果は以下のような JSON として返す

```json
{
  "database": "business_insight",
  "tables": [
    "fact_internet_sales",
    "dim_product",
    "dim_product_subcategory",
    "dim_product_category",
    "dim_date",
    "dim_sales_territory"
  ],
  "count": 6
}
```

これにより Agent は、  
分析に利用できるテーブル名を System Prompt に固定せずに確認できる

---

### 3.2 get_database_schemas

`get_database_schemas` は、  
指定した複数テーブルの Column / Data Type を取得する Tool である

入力例

```json
{
  "database_name": "business_insight",
  "table_names": [
    "fact_internet_sales",
    "dim_date",
    "dim_sales_territory"
  ]
}
```

Lambda では Glue の `get_table()` を利用する

```python
response = glue.get_table(
    DatabaseName=database_name,
    Name=table_name,
)
```

取得した情報から、

```python
response["Table"]["StorageDescriptor"]["Columns"]
```

を参照し、カラム名とデータ型を返す

```json
{
  "database": "business_insight",
  "tables": [
    {
      "name": "fact_internet_sales",
      "columns": [
        {
          "name": "orderdatekey",
          "type": "string"
        },
        {
          "name": "salesterritorykey",
          "type": "string"
        },
        {
          "name": "salesamount",
          "type": "string"
        }
      ]
    },
    {
      "name": "dim_date",
      "columns": [
        {
          "name": "datekey",
          "type": "string"
        },
        {
          "name": "englishdaynameofweek",
          "type": "string"
        }
      ]
    }
  ],
  "count": 2
}
```

複数テーブルをまとめて取得できるようにすることで、  
Tool 呼び出し回数を減らし、Agent が必要な情報を一度に取得できるようにした

---

### 3.3 query_athena

`query_athena` は、  
Agent が生成した SELECT SQL を Athena に実行する Tool である

Agent が、

```text
「金曜日の国別売上を教えて」
```

という自然言語を受け取った場合、  
Agent は取得したテーブル一覧とスキーマ情報をもとに SQL を生成する

Lambda は SQL の内容を分析・生成するのではなく、  
受け取った SQL を検証したうえで Athena に実行する

```text
Agent
  │
  │ SQL生成
  ▼
query_athena
  │
  │ SQL実行
  ▼
Amazon Athena
```

この分離により、  
Lambda に Text2SQL のロジックを持たせる必要がなくなる

---

### 3.4 Lambda 単体テスト

Gateway に登録する前に、各 Lambda を単体で確認する

#### list_database_tables

```json
{
  "database_name": "business_insight"
}
```

![Lambdaテスト](./images/07-18_lambda_test_list_tables.png)

6つのテーブルが返却されることを確認した

![Lambdaテスト結果](./images/07-19_lambda_test_result_list_tables.png)

#### get_database_schemas

```json
{
  "database_name": "business_insight",
  "table_names": [
    "fact_internet_sales",
    "dim_date",
    "dim_sales_territory"
  ]
}
```

![Lambdaテスト](./images/07-20_lambda_get_schema.png)

指定した各テーブルのカラム名・データ型が返却されることを確認した

![Lambdaテスト結果](./images/07-21_lambda_result_get_schema.png)

#### query_athena

正常系

```json
{
  "sql": "SELECT * FROM business_insight.dim_sales_territory LIMIT 3"
}
```

![Lambdaテスト](./images/07-10_lambda_test.png)

Agent が扱いやすいように、Athena のレスポンスを以下のような JSON に整形する

```json
{
  "columns": [
    "salesterritorykey",
    "salesterritoryregion",
    "salesterritorycountry"
  ],
  "rows": [
    {
      "salesterritorykey": "1",
      "salesterritoryregion": "Northwest",
      "salesterritorycountry": "United States"
    }
  ],
  "count": 3
}
```

![Lambdaテスト結果](./images/07-11_lambda_test_result.png)

異常系として `DELETE` を実行する

```json
{
  "sql": "DELETE FROM business_insight.dim_sales_territory"
}
```

![Lambdaテスト（異常系）](./images/07-12_lambda_test2.png)

Lambda が以下のエラーを返すことを確認した

```text
Only SELECT queries are allowed
```

![Lambdaテスト結果（異常系）](./images/07-13_lambda_test_result2.png)

分析 Tool として不要な更新系 SQL を Lambda 側で拒否することで、  
System Prompt だけに安全性を依存しない構成としている

---

## 4. Tool Schema

AgentCore Gateway に Lambda を Tool として登録するため、  
各 Tool に `tool-schema.json` を作成する

### 4.1 list_database_tables

```json
[
  {
    "name": "list_database_tables",
    "description": "Returns the table names in the specified AWS Glue Data Catalog database.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "database_name": {
          "type": "string",
          "description": "AWS Glue Data Catalog database name."
        }
      },
      "required": [
        "database_name"
      ]
    }
  }
]
```

### 4.2 get_database_schemas

```json
[
  {
    "name": "get_database_schemas",
    "description": "Returns column names and data types for multiple tables in the specified AWS Glue Data Catalog database.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "database_name": {
          "type": "string",
          "description": "AWS Glue Data Catalog database name."
        },
        "table_names": {
          "type": "array",
          "items": {
            "type": "string"
          },
          "description": "Table names whose schemas should be retrieved."
        }
      },
      "required": [
        "database_name",
        "table_names"
      ]
    }
  }
]
```

### 4.3 query_athena

```json
[
  {
    "name": "query_athena",
    "description": "Execute a SELECT query against the Business Insight Athena database.",
    "inputSchema": {
      "type": "object",
      "properties": {
        "sql": {
          "type": "string",
          "description": "SELECT query to execute in Amazon Athena."
        }
      },
      "required": [
        "sql"
      ]
    }
  }
]
```

`agentcore add gateway-target` で使用する Tool Schema は、  
トップレベルを JSON Array とする必要がある

```text
[
  { Tool Definition }
]
```

Object のみを記述した場合は、以下のエラーとなる

```text
Tool schema file must contain a JSON array
```

---

## 5. AgentCore Gateway

### 5.1 Gateway の作成

Agent と Tool の間に AgentCore Gateway を作成する

```bash
agentcore add gateway \
  --name BusinessInsightGateway \
  --authorizer-type NONE
```

![AgentCore Gateway](./images/07-14_agentcore_gateway.png)

今回の検証では認証方式として `NONE` を利用する

実運用時には、  
システム要件に応じて適切な認証・認可方式を検討する必要がある

---

### 5.2 Gateway Target の作成

作成した各 Lambda を Gateway Target として登録する

```text
BusinessInsightGateway
├── ListDatabaseTablesTarget
├── GetDatabaseSchemasTarget
└── AthenaQueryTarget
```

例として Athena Query Tool は以下で登録する

```bash
agentcore add gateway-target \
  --name AthenaQueryTarget \
  --type lambda-function-arn \
  --lambda-arn arn:aws:lambda:ap-northeast-1:<AWS_ACCOUNT_ID>:function:<ATHENA_QUERY_FUNCTION_NAME> \
  --tool-schema-file tools/athena_query/tool-schema.json \
  --gateway BusinessInsightGateway
```

同様に、

- `list_database_tables`
- `get_database_schemas`

についても、それぞれ Gateway Target として登録する

Gateway URL を Runtime に設定するだけでは Tool は公開されない

`gateway-target` を登録することで、  
Gateway が各 Tool を MCP Tool として公開できるようになる

![AgentCore Gateway Target](./images/07-22_agentcore_gateway_target.png)

---

### 5.3 agentcore.json

Gateway と Target を追加すると、  
`agentcore/agentcore.json` に Gateway 設定が反映される

概略は以下となる

```json
{
  "agentCoreGateways": [
    {
      "name": "BusinessInsightGateway",
      "targets": [
        {
          "name": "ListDatabaseTablesTarget"
        },
        {
          "name": "GetDatabaseSchemasTarget"
        },
        {
          "name": "AthenaQueryTarget"
        }
      ],
      "authorizerType": "NONE"
    }
  ]
}
```

実際のファイルには Lambda ARN など環境固有の値が含まれるため、  
公開リポジトリでは必要に応じてマスクしたサンプルファイルとして管理する

---

## 6. Runtime から Gateway への接続

### 6.1 MCP Client

Runtime から AgentCore Gateway の Tool を利用するため、  
Strands Agent に MCP Client を設定する

概念的には以下の流れとなる

```text
AgentCore Runtime
        │
        ▼
MCP Client
        │
        ▼
AgentCore Gateway
        │
        ▼
MCP Tools
```

Runtime は Gateway から Tool 一覧を取得し、  
取得した Tool を Strands Agent に渡す

---

### 6.2 Gateway URL

`agentcore deploy` 後、  
Runtime には Gateway に接続するための環境変数が設定される

```text
AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_URL
AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_AUTH_TYPE
```

例

```text
AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_URL=
https://<GATEWAY_NAME>.gateway.bedrock-agentcore.ap-northeast-1.amazonaws.com/mcp

AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_AUTH_TYPE=NONE
```

Runtime はこの URL を利用して MCP 経由で Gateway へ接続する

---

### 6.3 Runtime の再デプロイ

Gateway / Target の設定と Runtime 側の MCP 対応が完了したら、  
Runtime を再デプロイする

```bash
agentcore deploy
```

今回の構成では `agentcore deploy` によって、  
Runtime に Gateway 関連の環境変数が自動設定された

最終的なデプロイの流れは以下となる

```text
agentcore add gateway
        │
        ▼
agentcore add gateway-target
        │
        ▼
agentcore.json 更新
        │
        ▼
Runtime側 MCP Client 実装
        │
        ▼
agentcore deploy
        │
        ▼
Runtimeへ Gateway URL / Auth Type 設定
```

---

### 6.4 Runtime 設定の確認

Runtime の設定は AWS CLI から確認できる

```bash
aws bedrock-agentcore-control get-agent-runtime \
  --agent-runtime-id <AGENT_RUNTIME_ID> \
  --profile <AWS_PROFILE>
```

以下のように Gateway の環境変数が設定されていれば、  
Runtime 側の接続設定が反映されている

```json
{
  "environmentVariables": {
    "AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_AUTH_TYPE": "NONE",
    "AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_URL": "https://<GATEWAY_NAME>.gateway.bedrock-agentcore.ap-northeast-1.amazonaws.com/mcp"
  }
}
```

---

## 7. MCP Tool の取得確認

Runtime を起動すると、  
MCP Client が AgentCore Gateway に接続する

CloudWatch Logs では以下のように Gateway の `/mcp` エンドポイントへの通信を確認できる

```text
HTTP Request:
POST https://<GATEWAY_NAME>.gateway.bedrock-agentcore.ap-northeast-1.amazonaws.com/mcp

HTTP/1.1 200 OK
```

MCP のプロトコルネゴシエーション後、  
Gateway から利用可能な Tool 一覧を取得する

例

```text
[
  'ListDatabaseTablesTarget___list_database_tables',
  'GetDatabaseSchemasTarget___get_database_schemas',
  'AthenaQueryTarget___query_athena'
]
```

Tool 名は以下の形式で公開される

```text
<Target Name>___<Tool Name>
```

これにより、

```text
Runtime
  ↓
MCP Client
  ↓
AgentCore Gateway
  ↓
3つのMCP Tool
```

までの接続を確認できる

---

## 8. E2E 検証

### 8.1 System Prompt

現在は System Prompt にデータベース名のみを設定する

```text
business_insight
```

テーブル名やカラム名は固定せず、  
Agent が Tool を利用して調べる

Tool 利用の流れとして、

```text
1. list_database_tables
2. get_database_schemas
3. query_athena
```

を設定する

これにより、  
System Prompt にデータスキーマを固定する方式から、  
Agent 自身が必要な情報を取得する方式へ変更した

---

### 8.2 自然言語による分析

Runtime に以下の質問を送信する

```bash
agentcore invoke \
  --runtime BusinessInsightAgent \
  "金曜日の国別売上を教えて"
```

Agent は質問を受け取ると、  
販売データを分析するために必要な情報を Tool から取得する

概念的な処理は以下となる

```text
「金曜日の国別売上を教えて」
        │
        ▼
Agent
        │
        │ テーブル一覧を確認
        ▼
list_database_tables
        │
        ▼
fact_internet_sales
dim_date
dim_sales_territory
...
        │
        ▼
Agent
        │
        │ 必要なテーブルを選択
        ▼
get_database_schemas
        │
        ▼
Column / Data Type
        │
        ▼
Agent
        │
        │ SQL生成
        ▼
query_athena
        │
        ▼
Amazon Athena
        │
        ▼
Query Result
        │
        ▼
Agent
        │
        ▼
自然言語による回答
```

Agent は以下のように回答を行う  

![Athena Query Toolを利用した回答](./images/07-15_agent_answer.png)

これにより、  
**Agent が自らテーブルを発見し、スキーマを調査してから SQL を生成するフロー** を構築できた

---

### 8.3 データ型を考慮した SQL

今回の Glue Table では `salesamount` が `string` として定義されている

Agent は `get_database_schemas` からデータ型を取得することで、  
集計時には `DECIMAL` への変換が必要であることを判断できる

```sql
SUM(CAST(f.salesamount AS DECIMAL(18, 4)))
```

最終的には以下に相当する SQL で分析を行う

```sql
SELECT
    st.salesterritorycountry AS country,
    SUM(CAST(f.salesamount AS DECIMAL(18, 4))) AS total_sales
FROM business_insight.fact_internet_sales AS f
INNER JOIN business_insight.dim_sales_territory AS st
    ON f.salesterritorykey = st.salesterritorykey
INNER JOIN business_insight.dim_date AS dt
    ON f.orderdatekey = dt.datekey
WHERE
    dt.englishdaynameofweek = 'Friday'
GROUP BY
    st.salesterritorycountry
ORDER BY
    total_sales DESC;
```

Athena で集計結果を取得し、  
Agent が自然言語による分析結果を返却できることを確認した

![Athena 実行結果](./images/07-16_athena_result.png)

---

## 9. トラブルシューティング

### 9.1 Lambda Asset のパス

CDK で Lambda を作成した際、  
`lambda.Code.fromAsset()` の相対パスが想定と異なる場所を参照した

```text
Cannot find asset at .../tools/athena_query
```

Asset が空の場合は Lambda 作成時に以下のエラーとなる場合もある

```text
Uploaded file must be a non-empty zip
```

CDK から見た Asset Path を正しく設定する必要がある

---

### 9.2 Tool Schema は JSON Array

Tool Schema を単一 Object として定義した場合、  
Gateway Target の追加時に以下のエラーとなった

```text
Tool schema file must contain a JSON array
```

以下のようにトップレベルを Array とする必要がある

```json
[
  {
    "name": "query_athena"
  }
]
```

---

### 9.3 Gateway URL の手動設定

当初は Runtime に Gateway URL を設定するため、  
AWS CLI の `update-agent-runtime` を利用した

しかし `update-agent-runtime` では環境変数だけではなく、

- Runtime Artifact
- IAM Role
- Network Configuration

など既存設定も必要となる

最終的には `agentcore deploy` によって、

```text
AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_URL
AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_AUTH_TYPE
```

が Runtime に自動設定されることを確認した

そのため、通常のデプロイフローでは Gateway URL の手動更新は不要となった

---

### 9.4 Runtime initialization timeout

Runtime の更新時、一時的に以下のエラーが発生した

```text
Runtime initialization time exceeded.
Please make sure that initialization completes in 30s.
```

CloudWatch Logs を確認し、

- Runtime の初期化
- MCP Client の初期化
- Gateway 接続
- Tool 一覧取得

のどこまで到達しているかを確認することで切り分けを行った

最終的には Gateway への接続に成功し、  
Tool 一覧を取得できることを確認した

---

### 9.5 salesamount のデータ型

最初の E2E 実行では、Agent が `salesamount` に対してそのまま `SUM()` を実行したため Athena で失敗した

```text
FUNCTION_NOT_FOUND:
Unexpected parameters (varchar) for function sum
```

現在の Glue Table では `salesamount` が `string` として定義されているため、

```sql
SUM(f.salesamount)
```

では集計できない

`DECIMAL` へ変換してから集計する必要がある

```sql
SUM(CAST(f.salesamount AS DECIMAL(18, 4)))
```

この問題をきっかけに、  
Text2SQL ではテーブル構造だけでなく **データ型の分かりやすさも重要**であることを確認できた

---

## 10. まとめ

本章では以下を実装・検証した

- Athena Query Lambda の作成
- `SELECT` のみ許可する SQL ガード
- Glue Table 一覧取得 Tool の作成
- Glue Schema 取得 Tool の作成
- 複数テーブルのスキーマ一括取得
- Tool Schema の作成
- AgentCore Gateway の作成
- 3つの Gateway Target の登録
- Runtime から Gateway への MCP 接続
- Gateway から MCP Tool 一覧を取得
- Agent による Tool の利用
- テーブル一覧 → スキーマ取得 → SQL実行の分析フロー
- 自然言語から Athena 分析までの E2E 検証

最終的に以下のフローを構築できた

```text
Natural Language
        │
        ▼
AgentCore Runtime
        │
        ▼
list_database_tables
        │
        ▼
get_database_schemas
        │
        ▼
Text2SQL
        │
        ▼
query_athena
        │
        ▼
Amazon Athena
        │
        ▼
Query Result
        │
        ▼
Agent
        │
        ▼
Business Insight
```

これにより、  
Agent にテーブル名やカラム名を固定で与えなくても、  
**Agent 自身がデータ構造を確認したうえで SQL を生成・実行できる構成**となった

一方で、現在の Glue Data Catalog から取得できる情報だけでは、  
テーブル間の JOIN 関係を明示的に表現できないという課題も残る

---

## 11. 今後やること

次のステップでは、  
Amazon Bedrock AgentCore Observability を利用して Agent の実行フローを可視化する

具体的には、

- どの Tool を選択したか
- どの順序で Tool を実行したか
- Tool にどのような入力を渡したか
- どの SQL を生成したか
- Tool の実行時間
- エラーや再試行

などを確認する

```text
User Request
     │
     ▼
list_database_tables
     │
     ▼
get_database_schemas
     │
     ▼
query_athena
     │
     ▼
Final Response
```

この Tool Call の実行トレースを取得できれば、  
Agent がどのようにデータ分析を進めているかを観測しやすくなる

さらに最終的には、

1. 現在のデータ構造
2. スタースキーマ化したデータ構造

に対して同じ自然言語の分析条件を与え、

- Tool 呼び出し回数
- JOIN 数
- 生成 SQL
- SQL エラー
- 再試行
- 実行時間
- 分析結果
- Agent の回答精度

を比較する

これにより、  
**AI Agent にとって扱いやすいデータ構造とは何か** を Text2SQL と Observability の両面から検証する

---
