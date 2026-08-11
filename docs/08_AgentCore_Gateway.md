<!-- omit in toc -->
# 08 AgentCore Gateway

<!-- omit in toc -->
## 目次

- [1. 概要](#1-概要)
- [2. アーキテクチャ](#2-アーキテクチャ)
- [3. Athena Query Tool](#3-athena-query-tool)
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

本章では、Agent が自然言語による依頼をもとに Athena へ SQL を実行できるように、  
Amazon Bedrock AgentCore Gateway を利用して Athena Query Tool を接続する

最終的な処理の流れは以下となる

``` text
Natural Language
        │
        ▼
AgentCore Runtime
        │
        │ MCP
        ▼
AgentCore Gateway
        │
        ▼
AthenaQueryTarget
        │
        ▼
Lambda
        │
        ▼
Amazon Athena
```

Agent 自身が Athena API を直接操作するのではなく、  
Agent は SQL を生成し、実際のクエリ実行は Tool として実装した Lambda が担当する  

これにより、Agent の推論処理とデータアクセス処理を分離できる

---

## 2. アーキテクチャ

今回追加するコンポーネントは以下となる

| Component | Role |
| --- | --- |  
| AgentCore Runtime | Strands Agent の実行 |
| AgentCore Gateway | Runtime と Tool の接続 |
| MCP               | Runtime から Gateway の Tool を利用するためのプロトコル |
| AthenaQueryTarget | Gateway に登録する Tool Target |
| Lambda            | Agent が生成した SQL の検証・実行 |
| Amazon Athena     | S3 上の販売データを分析 |

全体の関係は以下となる

``` text
┌─────────────────────┐
│ AgentCore Runtime   │
│                     │
│ Strands Agent       │
└──────────┬──────────┘
           │
           │ MCP
           ▼
┌─────────────────────┐
│ AgentCore Gateway   │
│                     │
│ BusinessInsight     │
│ Gateway             │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ AthenaQueryTarget   │
│ query_athena        │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Lambda              │
│ Athena Query Tool   │
└──────────┬──────────┘
           │
           ▼
      Amazon Athena
```

---

## 3. Athena Query Tool

### 3.1 Tool 設計

Athena Query Tool の役割はシンプルにする

Agent が、

``` text
「金曜日の国別売上を教えて」
```

という自然言語を受け取った場合、Agent 側で分析に必要な SQL を考える

Lambda は SQL の内容を分析・生成するのではなく、 受け取った SQL
を検証したうえで Athena に実行する

``` text
User
  │
  │ Natural Language
  ▼
Agent
  │
  │ SQL生成
  ▼
query_athena
  │
  │ SQL実行
  ▼
Athena
```

この分離により、Lambda に Text2SQL のロジックを持たせる必要がなくなる

### 3.2 Lambda

Lambda は CDK から作成する

例として以下のように Lambda Function を定義する

``` typescript
const athenaQueryFunction = new lambda.Function(
  this,
  "AthenaQueryFunction",
  {
    runtime: lambda.Runtime.PYTHON_3_12,
    handler: "handler.lambda_handler",
    code: lambda.Code.fromAsset("../tools/athena_query"),
    timeout: Duration.seconds(30),
    environment: {
      ATHENA_DATABASE: database.ref,
      ATHENA_WORKGROUP: "business-insight",
    },
  },
);
```

Lambda のコードは以下のように Tool 単位で配置する

``` text
tools/
└── athena_query/
    ├── handler.py
    └── tool-schema.json
```

### 3.3 Athena の非同期実行

Athena のクエリ実行は非同期となる

まず `start_query_execution()` を呼び出すと、  
クエリ結果そのものではなく `QueryExecutionId` が返却される

``` text
Lambda
  │
  │ start_query_execution()
  ▼
Athena
  │
  ▼
QueryExecutionId
```

その後、`get_query_execution()` で状態を確認する

``` text
QUEUED
  ↓
RUNNING
  ↓
SUCCEEDED
```

クエリが `SUCCEEDED` になった後、  
`get_query_results()` から結果を取得する

``` text
start_query_execution()
        │
        ▼
QueryExecutionId
        │
        ▼
get_query_execution()
        │
        ▼
SUCCEEDED
        │
        ▼
get_query_results()
```

### 3.4 SELECT のみ許可する

今回の Tool は分析用途であるため、  
Agent から実行可能な SQL を `SELECT` に限定する

例えば Lambda 側で SQL を検証し、 `SELECT` 以外の場合はエラーとする

``` python
if not sql.lstrip().upper().startswith("SELECT"):
    raise ValueError("Only SELECT queries are allowed")
```

これにより、  
Agent が誤って以下のような SQL を生成した場合でも実行されない

``` sql
DELETE FROM business_insight.dim_sales_territory;
```

Tool 側にも制約を設けることで、  
Agent のプロンプトだけに安全性を依存しない構成とする  

### 3.5 Lambda 単体テスト

まず Lambda コンソールから正常系を確認する

``` json
{
  "sql": "SELECT * FROM business_insight.dim_sales_territory LIMIT 3"
}
```

![Lambdaテスト](./images/07-10_lambda_test.png)

実行結果は、Agent が扱いやすいよう以下のような JSON へ整形する

``` json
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

続いて異常系として `DELETE` を実行する

``` json
{
  "sql": "DELETE FROM business_insight.dim_sales_territory"
}
```

![Lambdaテスト（異常系）](./images/07-12_lambda_test2.png)

Lambda が以下のエラーを返すことを確認した

``` text
Only SELECT queries are allowed
```

![Lambdaテスト結果（異常系）](./images/07-13_lambda_test_result2.png)

これにより、正常系と異常系の両方について Tool の基本動作を確認できた

---

## 4. Tool Schema

### 4.1 tool-schema.json

AgentCore Gateway に Lambda を Tool として登録するため、  
Tool Schemaを作成する

今回の Tool は SQL を1つ受け取る

``` json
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

``` text
[
  { Tool Definition }
]
```

Object のみを記述した場合は、以下のエラーとなる

``` text
Tool schema file must contain a JSON array
```

---

## 5. AgentCore Gateway

### 5.1 Gateway の作成

Agent と Tool の間に AgentCore Gateway を作成する

``` bash
agentcore add gateway \
  --name BusinessInsightGateway \
  --authorizer-type NONE
```

![AgentCore Gateway](./images/07-14_agentcore_gateway.png)

今回の検証では認証方式として `NONE` を利用する

実運用時には、システム要件に応じて適切な認証・認可方式を検討する必要がある

### 5.2 Gateway Target の作成

続いて、Athena Query Lambda を Gateway Target として登録する

``` bash
agentcore add gateway-target \
  --name AthenaQueryTarget \
  --type lambda-function-arn \
  --lambda-arn arn:aws:lambda:ap-northeast-1:<AWS_ACCOUNT_ID>:function:<ATHENA_QUERY_FUNCTION_NAME> \
  --tool-schema-file tools/athena_query/tool-schema.json \
  --gateway BusinessInsightGateway
```

![AgentCore Gateway Target](./images/07-17_agentcore-gateway-target.png)

Gateway と Gateway Target は役割が異なる点に注意

``` text
BusinessInsightGateway
        │
        │ Target登録
        ▼
AthenaQueryTarget
        │
        ▼
query_athena
        │
        ▼
Lambda
```

Gateway URL を Runtime に設定するだけでは Tool は公開されない

`gateway-target` を登録することで、  
Gateway が `query_athena` Tool を公開できるようになる

### 5.3 agentcore.json

Gateway と Target を追加すると、  
`agentcore/agentcore.json` に Gateway設定が反映される

概略は以下となる

``` json
{
  "agentCoreGateways": [
    {
      "name": "BusinessInsightGateway",
      "protocolType": "None",
      "targets": [
        {
          "name": "AthenaQueryTarget",
          "targetType": "lambdaFunctionArn",
          "lambdaFunctionArn": {
            "lambdaArn": "arn:aws:lambda:ap-northeast-1:<AWS_ACCOUNT_ID>:function:<ATHENA_QUERY_FUNCTION_NAME>",
            "toolSchemaFile": "tools/athena_query/tool-schema.json"
          }
        }
      ],
      "authorizerType": "NONE",
      "enableSemanticSearch": true,
      "exceptionLevel": "NONE"
    }
  ]
}
```

---

## 6. Runtime から Gateway への接続

### 6.1 MCP Client

Runtime から AgentCore Gateway の Tool を利用するため、  
Strands Agent に MCP Client を設定する

概念的には以下の流れとなる

``` text
create_agent()
    │
    ├── BedrockModel
    │
    ├── System Prompt
    │
    └── MCP Client
            │
            ▼
      AgentCore Gateway
```

Runtime 起動時に Gateway へ接続し、  
利用可能な Tool を取得して Agentに渡す

### 6.2 Gateway URL

`agentcore deploy` 後、  
Runtime には Gateway に接続するための環境変数が設定される

``` text
AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_URL
AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_AUTH_TYPE
```

例:

``` text
AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_URL=
https://<GATEWAY_NAME>.gateway.bedrock-agentcore.ap-northeast-1.amazonaws.com/mcp

AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_AUTH_TYPE=NONE
```

Runtime はこの URL を利用して MCP 経由で Gateway へ接続する

### 6.3 Runtime の再デプロイ

Gateway / Target の設定と Runtime 側の MCP 対応が完了したら、  
Runtime を再デプロイする

``` bash
agentcore deploy
```

今回の構成では、`agentcore deploy` によって  
Runtime に Gateway 関連の環境変数が設定された

そのため、Gateway URL を `update-agent-runtime` で個別に設定する必要はない

最終的なデプロイの流れは以下となる

``` text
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

### 6.4 Runtime 設定の確認

Runtime の設定は AWS CLI から確認できる

``` bash
aws bedrock-agentcore-control get-agent-runtime \
  --agent-runtime-id <AGENT_RUNTIME_ID> \
  --profile <AWS_PROFILE>
```

以下のように Gateway の環境変数が設定されていれば、  
Runtime側の接続設定が反映されている

``` json
{
  "environmentVariables": {
    "AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_AUTH_TYPE": "NONE",
    "AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_URL": "https://<GATEWAY_NAME>.gateway.bedrock-agentcore.ap-northeast-1.amazonaws.com/mcp"
  }
}
```

---

## 7. MCP Tool の取得確認

Runtime を起動すると、MCP Client が AgentCore Gateway に接続する

CloudWatch Logs では以下のように  
Gateway の `/mcp` エンドポイントへの通信を確認できた

``` text
HTTP Request:
POST https://<GATEWAY_NAME>.gateway.bedrock-agentcore.ap-northeast-1.amazonaws.com/mcp

HTTP/1.1 200 OK
```

MCP のプロトコルネゴシエーション後、  
Gateway から利用可能な Tool が返却される

``` text
['AthenaQueryTarget___query_athena']
```

Tool 名は以下のような形で公開される

``` text
<Target Name>___<Tool Name>
```

今回の場合は、

``` text
AthenaQueryTarget
        +
query_athena
        ↓
AthenaQueryTarget___query_athena
```

となり、  

``` text
Runtime
  ↓
MCP Client
  ↓
AgentCore Gateway
  ↓
AthenaQueryTarget
  ↓
query_athena
```

までの接続を確認できた

---

## 8. E2E 検証

### 8.1 自然言語による分析

最後に Runtime に自然言語で分析を依頼する

``` bash
agentcore invoke \
  --runtime BusinessInsightAgent \
  "金曜日の国別売上を教えて"
```

Agent は質問内容から、

-   売上金額
-   販売地域
-   曜日

が必要であると判断し、Athena Query Tool を利用する

![Athena Query Toolを利用した回答](./images/07-15_agent_answer.png)

### 8.2 生成する SQL

今回の分析では以下の SQL に相当する処理が必要となる

``` sql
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

Athena コンソールから同じ条件で実行し、  
国別の金曜日の売上を取得できることを確認した

![Athena 実行結果](./images/07-16_athena_result.png)

### 8.3 E2E の処理フロー

今回の検証によって、以下の一連の処理が動作することを確認できた

``` text
「金曜日の国別売上を教えて」
        │
        ▼
Strands Agent
        │
        │ SQL生成
        ▼
AthenaQueryTarget___query_athena
        │
        ▼
AgentCore Gateway
        │
        ▼
Lambda
        │
        │ start_query_execution()
        ▼
Amazon Athena
        │
        │ Query Result
        ▼
Lambda
        │
        │ JSON
        ▼
Agent
        │
        │ 分析・整形
        ▼
自然言語による回答
```

これにより、  
**自然言語から Athena の分析結果を取得する最初の E2Eフロー** を構築できた

---

## 9. トラブルシューティング

今回の実装ではいくつかの問題が発生した

これらは AgentCore Gateway / Tool を実装するうえで重要なポイントとなる

### 9.1 Lambda Asset のパス

CDK で Lambda を作成した際、  
`lambda.Code.fromAsset()` の相対パスが想定と異なる場所を参照した

``` text
Cannot find asset at .../tools/athena_query
```

CDK の Asset Path は、  
単純に現在のシェルの `pwd` だけを基準に考えるのではなく、  
CDKアプリケーションから実際にどのパスへ解決されるかを確認する必要がある

Asset が空の場合は Lambda 作成時に以下のエラーになる場合もある

``` text
Uploaded file must be a non-empty zip
```

### 9.2 Tool Schema は JSON Array

最初は Tool Schema を単一 Object として定義していたため、  
Gateway Target の追加時に以下のエラーとなった

``` text
Tool schema file must contain a JSON array
```

以下の形式に修正する

``` json
[
  {
    "name": "query_athena"
  }
]
```

### 9.3 Gateway URL の手動設定

当初は Runtime に Gateway URL を設定するため、  
AWS CLI の `update-agent-runtime` を利用した

しかし `update-agent-runtime` では環境変数だけではなく、  
Runtime Artifact、IAM Role、Network Configuration など既存設定も必要となる

例えば以下のようなエラーが発生した

``` text
the following arguments are required:
--agent-runtime-artifact, --role-arn
```

さらに Network Configuration が不足すると、

``` text
NetworkConfiguration is required
```

となる

最終的には `agentcore deploy` によって  
以下が Runtime に自動設定されることを確認した

``` text
AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_URL
AGENTCORE_GATEWAY_BUSINESSINSIGHTGATEWAY_AUTH_TYPE
```

そのため、
通常のデプロイフローでは Gateway URL の手動更新は不要となった

### 9.4 Runtime initialization timeout

MCP Client の接続処理を Runtime 初期化時に実行した際、  
一時的に以下のエラーが発生した

``` text
Runtime initialization time exceeded.
Please make sure that initialization completes in 30s.
```

Runtime 起動時には、

-   AWS SDK 初期化
-   Bedrock Model 初期化
-   MCP Client 初期化
-   Gateway 接続
-   Tool 一覧取得
-   Strands Agent 初期化

など複数の処理が発生する

CloudWatch Logs を確認し、  
どの処理まで到達しているかを追跡することが重要となる

最終的には Gateway への接続が成功し、 以下の Tool を取得できた

``` text
['AthenaQueryTarget___query_athena']
```

### 9.5 salesamount のデータ型

最初の E2E 実行では、 Agent が `salesamount` に対して
そのまま `SUM()` を実行したため Athena で失敗した

``` text
FUNCTION_NOT_FOUND:
Unexpected parameters (varchar) for function sum
```

現在の Glue Table では `salesamount` が `string` として定義されている

そのため以下では集計できない

``` sql
SUM(f.salesamount)
```

`DECIMAL` へ変換してから集計する必要がある

``` sql
SUM(CAST(f.salesamount AS DECIMAL(18, 4)))
```

今回の E2E 検証では、  
Agent にデータ型のルールを与えることで正しい SQL を生成できることを確認した

一方で、この対応は現在のデータ構造に依存している

今後スタースキーマ化する際には、  
`SalesAmount` 自体を `DECIMAL` として定義することで、

``` sql
SUM(f.salesamount)
```

のような単純な SQL で分析できるようにする

これは **AI Agent が扱いやすいデータ構造・データ型を設計する重要性** を示す例となった

---

## 10. まとめ

本章では以下を実装・検証した

-   Athena Query Lambda の作成
-   Athena の非同期クエリ実行
-   Athena Query Result の JSON 変換
-   `SELECT` のみ許可する SQL ガード
-   Lambda の正常系・異常系テスト
-   Tool Schema の作成
-   AgentCore Gateway の作成
-   AthenaQueryTarget の登録
-   Runtime から Gateway への MCP 接続
-   Gateway から Tool 一覧を取得
-   Agent による `query_athena` の呼び出し
-   自然言語から Athena 分析までの E2E 検証

最終的に以下のフローを構築できた

``` text
Natural Language
        │
        ▼
AgentCore Runtime
        │
        │ Text2SQL
        ▼
AgentCore Gateway
        │
        │ MCP Tool
        ▼
AthenaQueryTarget
        │
        ▼
Lambda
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

また今回の検証では、  
Tool を接続するだけでは高精度な Text2SQL は実現できず、

-   テーブル構造
-   JOIN Key
-   カラムの意味
-   データ型
-   SQL 制約

などの情報を Agent が正しく理解できることが重要であると分かった

---

## 11. 今後やること

現在は E2E 検証のため、  
Agent が SQL を生成するために必要なスキーマ情報を System Prompt から与えている

しかし、テーブルやカラムが増えるたびに System Prompt を更新する方式では、  
データ基盤の変更に追従しにくい

次のステップでは、

``` text
get_database_schema
```

Tool を実装し、  
Agent自身が分析に必要なデータベーススキーマを取得できる構成を検討する

``` text
User
  │
  ▼
Agent
  │
  │ Schemaが必要
  ▼
get_database_schema
  │
  ▼
Glue Data Catalog
  │
  ▼
Table / Column / Data Type
  │
  ▼
Agent
  │
  │ SQL生成
  ▼
query_athena
  │
  ▼
Athena
```

これにより、

``` text
System Prompt にスキーマを固定
```

する方式から、

``` text
Agent が必要なスキーマを Tool から取得
```

する方式へ移行する

さらに最終的には前章で検討した、

1.  現在のデータ構造
2.  スタースキーマ化したデータ構造

に対して同じ自然言語の分析条件を与え、

-   Tool の利用方法
-   生成 SQL
-   JOIN 数
-   SQL エラー
-   分析結果
-   Agent の回答精度

にどのような差が出るかを比較する

これにより、  
**AI Agent にとって扱いやすいデータ構造とは何か** を実際の Text2SQL を通して検証する

---
