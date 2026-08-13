<!-- omit in toc -->
# 09 AgentCore Observability

<!-- omit in toc -->
## 目次

- [1. 概要](#1-概要)
- [2. Observability の確認](#2-observability-の確認)
- [3. Agent の実行](#3-agent-の実行)
- [4. Trace の確認](#4-trace-の確認)
- [5. Agent の推論フロー](#5-agent-の推論フロー)
- [6. Tool Call の可視化](#6-tool-call-の可視化)
- [7. Athena Query のエラー](#7-athena-query-のエラー)
- [8. Tool Input から生成 SQL を確認する](#8-tool-input-から生成-sql-を確認する)
- [9. 失敗 SQL と成功 SQL の比較](#9-失敗-sql-と成功-sql-の比較)
- [10. Error Span が4件表示される理由](#10-error-span-が4件表示される理由)
- [11. Observability によるトラブルシューティング](#11-observability-によるトラブルシューティング)
- [12. Observability から分かったこと](#12-observability-から分かったこと)
- [13.  現在のデータ構造におけるベースライン](#13--現在のデータ構造におけるベースライン)
- [14. 今後の検証](#14-今後の検証)
- [15. まとめ](#15-まとめ)

---

## 1. 概要

本章では、Amazon Bedrock AgentCore Observability を利用し、  
Business Insight Agent の実行フローを可視化する

これまでの動作確認では、最終的に Agent が正しい回答を返せたかどうかは確認できたが、  

- Agent がどの Tool を選択したか
- Tool をどの順序で実行したか
- Tool にどのような引数を渡したか
- Tool 実行時にエラーが発生したか
- エラー後に Agent がどのように再試行したか
- 処理にどの程度の時間・トークン・コストが発生したか

までは確認しにくかった

AgentCore Observability を利用することで、これらを Trace / Span として確認できる

特に今回の Text2SQL では、Agent が生成した SQL の失敗と、その後の再試行まで確認できた

---

## 2. Observability の確認

AgentCore Runtime の Trace は、CloudWatch の Generative AI Observability から確認できる

AgentCore CLI からは以下のコマンドで Trace を確認できる

```bash
agentcore traces list
```

CLI から表示される Console URL を開くことで、対象 Runtime の Observability 画面へ直接移動できる

---

## 3. Agent の実行

以下の質問を Runtime に送信した

```bash
agentcore invoke \
  --runtime BusinessInsightAgent \
  "金曜日の国別売上を教えて"
```

Business Insight Agent には以下の3つの Tool を公開している

- list_database_tables
- get_database_schemas
- query_athena

System Prompt では、スキーマを推測して SQL を生成するのではなく、  
必要に応じてテーブル一覧とスキーマを取得してから Athena Query Tool を利用するよう指示している

---

## 4. Trace の確認

Agent 実行後、Observability の Trace 一覧に1件の Trace が記録された

![トレース](./images/09-00_observability_trace.png)

![トレース詳細](./images/09-01_observability_trace_2.png)

今回の実行では以下の情報を確認できた

```text
Latency     : 約33.65秒
Total Token : 14,807
Total Cost  : $0.061
Span        : 32
Error Span  : 4
```

Trace を開くことで、1回のユーザーリクエストに対して発生した  
Model Invocation、Tool Call、MCP 通信などをまとめて確認できる

これにより、単純な Runtime のログだけでは把握しにくい Agent の処理全体を追跡できる

---

## 5. Agent の推論フロー

Trace の Tree / Timeline から、Agent が以下の流れで処理していることを確認できた

```text
User Request
    │
    ▼
Model Invocation
    │
    ▼
list_database_tables
    │
    ▼
Model Invocation
    │
    ▼
get_database_schemas
    │
    ▼
Model Invocation
    │
    ▼
query_athena
    │
    └── Error
    │
    ▼
Model Invocation
    │
    ▼
query_athena
    │
    └── Error
    │
    ▼
Model Invocation
    │
    ▼
query_athena
    │
    └── Success
    │
    ▼
Model Invocation
    │
    ▼
Final Response
```

![トレースツリー](./images/09-02_observability_trace_tree.png)

Agent の出力からも、以下のような判断過程を確認できた

```text
まず、データベースのテーブル一覧を確認します。
関連しそうなテーブルのスキーマを確認します。
スキーマを確認できました。クエリを実行します。
再度クエリを実行します。
もう一度試みます。
金曜日の国別売上結果をお伝えします。
```

![Agent Output](./images/09-03_observability_agent_output.png)

この結果から、System Prompt で指定した、

```text
テーブル一覧取得
    ↓
スキーマ取得
    ↓
SQL生成
    ↓
Athena実行
```

という処理フローが実際に Agent によって選択されていることを確認できた

---

## 6. Tool Call の可視化

Timeline では各 Tool の実行時間も確認できる

特に今回の Trace では、

- ListDatabaseTablesTarget___list_database_tables
- GetDatabaseSchemasTarget___get_database_schemas
- AthenaQueryTarget___query_athena

が個別の Span として記録されている

![スパン](./images/09-04_observability_span.png)

そのため、

```text
Agent
  │
  ├── list_database_tables
  │
  ├── get_database_schemas
  │
  └── query_athena
```

という Tool の利用状況を視覚的に確認できる

これは Agent が本当にスキーマ取得 Tool を利用しているかを確認するうえでも有効である

---

## 7. Athena Query のエラー

今回の Trace では、  
`AthenaQueryTarget___query_athena` に Error が記録されていた

![ツール実行エラー](./images/09-05_observability_error.png)

Lambda の CloudWatch Logs を確認すると、  
Athena の StartQueryExecution で以下のエラーが発生していた

```log
InvalidRequestException:
line 2:32: mismatched input '国'. Expecting: <identifier>
```

![CloudWatchログ](./images/09-06_observability_error_log.png)

これにより、障害箇所を以下まで絞り込むことができる

```text
AgentCore Runtime
    │
    ▼
AgentCore Gateway
    │
    ▼
Athena Query Lambda
    │
    ▼
StartQueryExecution
    │
    ▼
SQL Syntax Error
```

Gateway や Lambda 自体への接続失敗ではなく、  
Agent が生成した SQL の構文に問題があることが分かった

---

## 8. Tool Input から生成 SQL を確認する

Observability の Span 詳細では、

```text
gen_ai.tool.call.arguments
```

から Agent が Tool に渡した引数を確認できる

今回失敗した `query_athena` では、以下に相当する SQL が生成されていた

```sql
SELECT
    t.salesterritorycountry AS 国,
    ROUND(SUM(CAST(f.salesamount AS DOUBLE)), 2) AS 売上合計
FROM fact_internet_sales f
JOIN dim_date d
    ON f.orderdatekey = d.datekey
JOIN dim_sales_territory t
    ON f.salesterritorykey = t.salesterritorykey
WHERE d.englishdaynameofweek = 'Friday'
GROUP BY
    t.salesterritorycountry
ORDER BY
    売上合計 DESC
```

![失敗クエリ](./images/09-07_observability_query_athena.png)

問題となったのは、日本語を SQL の Alias としてそのまま使用している部分である

```text
AS 国
AS 売上合計
```

Athena の SQL Parser はこの部分を識別子として正しく解釈できず、

```log
mismatched input '国'. Expecting: <identifier>
```

となった

つまり今回の失敗は、データ取得や JOIN 条件ではなく、Agent が生成した SQL の表現上の問題だった

---

## 9. 失敗 SQL と成功 SQL の比較

Agent は最初の SQL が失敗すると、  
そのエラーを受けて再度 Model Invocation を行い、SQL を修正して `query_athena` を再実行した

最終的には Athena Query が成功し、国別売上を取得できた

今回の重要なポイントは、Agent が単に失敗して処理を終了したのではなく、

```text
SQL生成
    ↓
Athena実行
    ↓
Syntax Error
    ↓
AgentへTool Errorを返却
    ↓
再推論
    ↓
SQL修正
    ↓
Athena再実行
    ↓
成功
```

という自己修正のループが発生したことである

失敗 SQL では日本語 Alias が使用されていた

```log
t.salesterritorycountry AS 国
ROUND(...) AS 売上合計
```

成功する SQL では、例えば以下のように ASCII の Alias を使用できる

```sql
SELECT
    st.salesterritorycountry AS country,
    ROUND(
        SUM(CAST(f.salesamount AS DOUBLE)),
        2
    ) AS total_sales
FROM fact_internet_sales AS f
INNER JOIN dim_sales_territory AS st
    ON f.salesterritorykey = st.salesterritorykey
INNER JOIN dim_date AS dt
    ON f.orderdatekey = dt.datekey
WHERE
    dt.englishdaynameofweek = 'Friday'
GROUP BY
    st.salesterritorycountry
ORDER BY
    total_sales DESC;
```

![成功クエリ](./images/09-08_observability_success_query.png)

主な違いは以下となる

| 観点	| 失敗 SQL | 成功 SQL |
| --- | --- | --- |
| 国カラム Alias | 国 | country |
| 売上 Alias | 売上合計	| total_sales |
| Athena 実行 | Syntax Error | Success |
| Agent の動作 | Tool Error を受けて再推論 | Query Result を利用して回答 |

この結果から、Text2SQL ではテーブル・カラム・データ型だけでなく、  
SQL の識別子や Alias の生成方法も Agent の成功率に影響することが分かった

---

## 10. Error Span が4件表示される理由

Trace 全体では Error が4件記録されている

![トレース](./images/09-00_observability_trace.png)

Timeline を確認すると、1回の Tool Call に対して、

```text
execute_tool AthenaQueryTarget___query_athena
    │
    └── mcp tools/call AthenaQueryTarget___query_athena
```

という親子の Span が作成されている

![スパン](./images/09-05_observability_error.png)

Athena Query が失敗すると、両方の Span に Error が記録される

そのため今回の結果は、

```text
Athena Query 失敗
    │
    ├── execute_tool    ERROR
    └── mcp tools/call  ERROR
```

が2回発生した結果、

```text
2回の Tool 実行失敗
        ×
2 Error Span
        =
4 Error Span
```

として表示されていると考えられる

したがって、Observability の Error 件数と実際の Tool 実行失敗回数は必ずしも一致しない

Trace の Tree / Timeline を確認して実際の Tool Call 単位で判断する必要がある

---

## 11. Observability によるトラブルシューティング

今回の検証では、Observability と Lambda Logs を組み合わせることで、  
以下の流れで原因を追跡できた

```text
最終回答
    │
    ▼
Agent Trace
    │
    ▼
Error Span
    │
    ▼
AthenaQueryTarget
    │
    ▼
gen_ai.tool.call.arguments
    │
    ▼
Agent が生成した SQL
    │
    ▼
Lambda CloudWatch Logs
    │
    ▼
Athena Error
```

特に gen_ai.tool.call.arguments が記録されていることで、  
「Agent が何を考えたか」だけではなく、「実際に Tool に何を渡したか」を確認できる

Text2SQL のデバッグでは非常に重要な情報となる

---

## 12. Observability から分かったこと

今回の検証により、AgentCore Observability を利用すると、

```text
Natural Language
    ↓
Model
    ↓
Tool Selection
    ↓
Tool Input
    ↓
Tool Execution
    ↓
Error
    ↓
Retry
    ↓
Final Response
```

という Agent の一連の実行フローを追跡できることを確認した

特に Text2SQL では以下を観測できる

- Tool の選択
- Tool Call の順序
- Tool Call 回数
- 生成 SQL
- SQL Error
- Retry
- Model Invocation
- Token
- Latency
- Cost
- 最終回答

これにより、正しい回答に到達するまで、  
「Agent がどの程度迷ったか」まで評価できるようになる

---

## 13.  現在のデータ構造におけるベースライン

今回の実行結果を、  
現在のスノーフレーク寄りデータ構造における Text2SQL のベースラインとして記録する

```text
Data Model   : 現在のスノーフレーク寄り構造
Question     : 金曜日の国別売上を教えて
Latency      : 約33.65秒
Total Token  : 14,807
Total Cost   : $0.061
Span         : 32
```

```text
Tool Flow:
  list_database_tables
        ↓
  get_database_schemas
        ↓
  query_athena
        ↓
  retry
        ↓
  query_athena
        ↓
  retry
        ↓
  query_athena
        ↓
  success
```

最終的には正しい回答を取得できたが、その過程で SQL Error と Retry が発生している

この「最終回答までの過程」も Text2SQL の評価対象とする

---

## 14. 今後の検証

今後、現在のデータ構造を利用して複数の Text2SQL パターンを実行し、  
Observability から Agent の挙動を記録する

その後、データをスタースキーマ化し、同じ自然言語による質問を再度実行する

比較対象は以下とする

| Metric | Snowflake-like | Star Schema |
| --- | --- | --- |
| Tool Call 数 | - | - |
| Schema 取得回数 |	- | - |
| JOIN 数 | - | - |
| SQL Retry 数 | - | - |
| SQL Error 数 | - | - |
| Span 数 | - | - |
| Token | - | - |
| Latency | - | - |
| Cost | - | - |
| 回答精度 | - | - |

これにより、  
データモデルの違いが AI Agent の Text2SQL にどのような影響を与えるかを定量的に比較する

最終的には、

```text
Data Model
    ↓
Schema Complexity
    ↓
Agent Reasoning
    ↓
Generated SQL
    ↓
Tool Calls / Retry
    ↓
Latency / Token / Cost
    ↓
Answer Quality
```

という関係を実測値から評価する

---

## 15. まとめ

本章では AgentCore Observability を利用し、  
Business Insight Agent の実行フローを可視化した

今回確認できた内容は以下となる

- Agent の Model Invocation を Trace として確認
- list_database_tables の利用を確認
- get_database_schemas の利用を確認
- query_athena の利用を確認
- Tool Call の実行順序を確認
- Tool に渡された SQL を確認
- Athena Query Error を確認
- Error 後の Agent の再推論を確認
- SQL を修正して再試行する挙動を確認
- 最終的な Athena Query の成功を確認
- Latency / Token / Cost を確認

特に今回の検証では、

```text
Agent が SQL を生成
        ↓
SQL Error
        ↓
Agent がエラーを認識
        ↓
再推論
        ↓
SQL を修正
        ↓
再実行
        ↓
最終的に成功
```

という Agent の自己修正プロセスを Observability から確認できた

これは Text2SQL Agent を評価・改善するうえで重要な情報となる

次のステップでは、  
この Observability を利用して現在のデータ構造における Text2SQL の挙動を計測し、  
その後スタースキーマ化したデータ構造と比較する

---
