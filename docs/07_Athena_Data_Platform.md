<!-- omit in toc -->
# 07 Athena Data Platform

<!-- omit in toc -->
## 目次

- [1. 概要](#1-概要)
- [2. アーキテクチャ \& データフロー](#2-アーキテクチャ--データフロー)
- [3. AdventureWorks Dataset](#3-adventureworks-dataset)
- [4. CDK](#4-cdk)
- [5. S3 Layout](#5-s3-layout)
- [6. Glue Data Catalog](#6-glue-data-catalog)
- [7. Athena Query](#7-athena-query)
- [8. JOIN 検証](#8-join-検証)
- [9. 集計クエリの検証](#9-集計クエリの検証)
- [10. 複数 Dimension を利用した分析](#10-複数-dimension-を利用した分析)
- [11. 現在のデータ構造とスタースキーマ](#11-現在のデータ構造とスタースキーマ)
- [12. データ型について](#12-データ型について)
- [13. まとめ](#13-まとめ)
- [14. 今後やること](#14-今後やること)

---

## 1. 概要

本章では、Business Insight Agent が販売データを分析するためのデータ分析基盤を構築する  

これまで実装した AgentCore Runtime は AI Agent の実行基盤であるが、  
実際に売上分析を行うには、Agent が利用できる分析用データが必要になる

今回は以下の AWS サービスを利用して、データ分析基盤を構築する  

- Amazon S3
- AWS Glue Data Catalog
- Amazon Athena

データセットには Microsoft が公開している AdventureWorksDW を利用する

[Microsoft Learn: AdventureWorks sample databases](https://learn.microsoft.com/en-us/sql/samples/adventureworks-install-configure?view=sql-server-ver17&utm_source=chatgpt.com)

[GitHub: data-warehouse-install-script](https://github.com/microsoft/sql-server-samples/tree/master/samples/databases/adventure-works/data-warehouse-install-script)

---

## 2. アーキテクチャ & データフロー

分析までの流れは以下となる

![Athena Data Platform](./images/07-00_data_platform_architecture.png)

各サービスの役割は以下の通り

| Service | Role |
|---------|------|
| Amazon S3 | CSV データ保存 |
| AWS Glue Data Catalog | テーブル定義・メタデータ管理 |
| Amazon Athena | SQL による分析 |
| CDK | Infrastructure as Code |

Athena は S3 上の CSV を直接分析するため、  
データベースサーバを用意することなく SQL による分析を行うことができる

---

## 3. AdventureWorks Dataset

今回使用したデータセットは以下となる  

| Table | Description |
| --- | --- |
| FactInternetSales | インターネット販売データ（Fact） |
| DimProduct | 商品情報 |
| DimProductSubcategory | 商品サブカテゴリ |
| DimProductCategory | 商品カテゴリ |
| DimDate | 日付情報 |
| DimSalesTerritory | 販売地域情報 |

`FactInternetSales` を中心として Dimension の情報を JOIN することで、  
商品カテゴリ別・地域別・期間別など、様々な軸で販売データを分析できる

今回の検証では、上記6テーブルを利用して分析を行う

---

## 4. CDK

今回は CDK を利用して以下のリソースを構築した

- Data Bucket
- Athena Query Result Bucket
- Glue Database
- Athena WorkGroup
- Glue Tables

データ分析基盤についても Infrastructure as Code として管理する  

Glue Table では、S3 上の各 CSV に対して以下を定義している

- S3 Location
- Column
- Data Type
- Delimiter
- SerDe

今回使用する CSV は `|` 区切りのため、以下のように `field.delim` を設定する

```typescript
serdeInfo: {
  serializationLibrary:
    "org.apache.hadoop.hive.serde2.lazy.LazySimpleSerDe",
  parameters: {
    "field.delim": "|",
  },
},
```

これにより、Athena から各フィールドを個別のカラムとして参照できる

---

## 5. S3 Layout

S3 上の CSV は以下のように保存しており、  
各フォルダが Glue Table と 1 対 1 に対応している

```text
raw/
├── fact_internet_sales/
├── dim_product/
├── dim_product_subcategory/
├── dim_product_category/
├── dim_date/
└── dim_sales_territory/
```

![S3 バケット](./images/07-01_s3_bucket.png)

---

## 6. Glue Data Catalog

Glue Data Catalog には AdventureWorks の各テーブルを登録する  

```
business_insight
├── fact_internet_sales
├── dim_product
├── dim_product_subcategory
├── dim_product_category
├── dim_date
└── dim_sales_territory
```

Athena は Glue Data Catalog のメタデータを利用することで、  
S3 上の CSV を SQL のテーブルとして扱うことができる

---

## 7. Athena Query

テーブル作成後、Athena から SQL を実行してデータを取得できることを確認する

```sql
SELECT *
FROM business_insight.fact_internet_sales
LIMIT 10;
```

正常にレコードが取得できれば、以下が正しく設定されていることを確認できる

- S3 Location
- Glue Table
- Column
- SerDe
- Delimiter

![SQL実行結果](./images/07-02_fact_internet_sales.png)

---

## 8. JOIN 検証

次に、Fact Table と Dimension Table を JOIN し、  
複数テーブルを利用した分析ができることを確認する

### 8.1 FactInternetSales × DimProduct

`ProductKey` を利用して、販売データと商品情報を JOIN する

```sql
SELECT
    f.productkey,
    p.englishproductname
FROM business_insight.fact_internet_sales AS f
INNER JOIN business_insight.dim_product AS p
    ON f.productkey = p.productkey
LIMIT 10;
```

これにより、販売データの商品キーから商品名を取得できることを確認した

![JOIN結果](./images/07-03_join_result_dimproduct.png)

### 8.2 Product Subcategory の JOIN

さらに `DimProductSubcategory` を JOIN する

```sql
SELECT
    f.productkey,
    p.englishproductname,
    ps.englishproductsubcategoryname
FROM business_insight.fact_internet_sales AS f
INNER JOIN business_insight.dim_product AS p
    ON f.productkey = p.productkey
INNER JOIN business_insight.dim_product_subcategory AS ps
    ON p.productsubcategorykey = ps.productsubcategorykey
LIMIT 10;
```

これにより、販売された商品のサブカテゴリまで取得できることを確認した

![JOIN結果](./images/07-04_join_result_dimproductsubcategory.png)

### 8.3 Product Category の JOIN

さらに `DimProductCategory` を JOIN する

```sql
SELECT
    f.productkey,
    p.englishproductname,
    ps.englishproductsubcategoryname,
    pc.englishproductcategoryname
FROM business_insight.fact_internet_sales AS f
INNER JOIN business_insight.dim_product AS p
    ON f.productkey = p.productkey
INNER JOIN business_insight.dim_product_subcategory AS ps
    ON p.productsubcategorykey = ps.productsubcategorykey
INNER JOIN business_insight.dim_product_category AS pc
    ON ps.productcategorykey = pc.productcategorykey
LIMIT 10;
```

これにより、

```text
FactInternetSales
        │
        │ ProductKey
        ▼
DimProduct
        │
        │ ProductSubcategoryKey
        ▼
DimProductSubcategory
        │
        │ ProductCategoryKey
        ▼
DimProductCategory
```

という JOIN 経路を利用して、  
販売データから商品カテゴリまで取得できることを確認した

![JOIN結果](./images/07-05_join_result_dimproductcategory.png)

---

## 9. 集計クエリの検証

JOIN したデータを利用して、商品カテゴリ別の売上金額を集計する

```sql
SELECT
    pc.englishproductcategoryname AS category,
    SUM(CAST(f.salesamount AS DECIMAL(18, 4))) AS total_sales
FROM business_insight.fact_internet_sales AS f
INNER JOIN business_insight.dim_product AS p
    ON f.productkey = p.productkey
INNER JOIN business_insight.dim_product_subcategory AS ps
    ON p.productsubcategorykey = ps.productsubcategorykey
INNER JOIN business_insight.dim_product_category AS pc
    ON ps.productcategorykey = pc.productcategorykey
GROUP BY
    pc.englishproductcategoryname
ORDER BY
    total_sales DESC;
```

実行結果として、以下の商品カテゴリ単位で売上金額を集計できることを確認した

- Bikes
- Accessories
- Clothing

これにより、

**Fact Table の数値データを Dimension の属性を軸として集計する**  
という分析処理を Athena で実行できることを確認した

![JOIN結果](./images/07-06_join_result_totalsales.png)

---

## 10. 複数 Dimension を利用した分析

商品情報だけでなく、日付と販売地域についても Dimension Table を作成した

### 10.1 DimDate

DimDate は日付に関する属性を保持する Dimension Table である

主に以下のような情報を持つ

- 日付
- 曜日
- 月
- 四半期
- 年
- 会計年度

Athena からデータを取得できることを確認する

```sql
SELECT *
FROM business_insight.dim_date
LIMIT 10;
```

![dim_date](./images/07-07_dim_date.png)

FactInternetSales.OrderDateKey と DimDate.DateKey を JOIN することで、  
販売データを曜日・月・年などの軸で分析できる

### 10.2 DimSalesTerritory

DimSalesTerritory は販売地域に関する属性を保持する Dimension Table である

主に以下のような情報を持つ

- Region
- Country
- Group

Athena からデータを取得できることを確認する

```sql
SELECT *
FROM business_insight.dim_sales_territory
LIMIT 10;
```

![dim_sales_territory](./images/07-08_dim_sales_territory.png)

FactInternetSales.SalesTerritoryKey と  
DimSalesTerritory.SalesTerritoryKey を JOIN することで、  
販売データを国・地域などの軸で分析できる

### 10.3 金曜日の国別売上

複数の Dimension を組み合わせた分析として、  
「金曜日の国別売上」を集計する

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

このクエリでは、

```text
FactInternetSales
    │
    ├── SalesTerritoryKey
    │       │
    │       ▼
    │   DimSalesTerritory
    │       │
    │       └── Country
    │
    └── OrderDateKey
            │
            ▼
        DimDate
            │
            └── DayOfWeek
```

という2つの Dimension を利用している

DimDate の EnglishDayNameOfWeek が Friday の販売データだけを抽出し、  
DimSalesTerritory の SalesTerritoryCountry ごとに売上金額を集計する

これにより、Fact Table に対して複数の Dimension を組み合わせ、  
条件抽出と集計を行えることを確認した

![JOIN結果](./images/07-09_join_result_dimdate.png)

---

## 11. 現在のデータ構造とスタースキーマ

今回の検証を通して、現在利用している AdventureWorks の商品関連テーブルと、  
スタースキーマの構造には違いがあることを確認した

### 11.1 現在のデータ構造

今回利用しているテーブルの関係は、概略として以下のようになる

```text
                            DimDate
                               ▲
                               │ OrderDateKey
                               │
DimProduct ◀── ProductKey ── FactInternetSales ── SalesTerritoryKey ──▶ DimSalesTerritory
    │
    │ ProductSubcategoryKey
    ▼
DimProductSubcategory
    │
    │ ProductCategoryKey
    ▼
DimProductCategory
```

`DimDate` と `DimSalesTerritory` は `FactInternetSales` から直接 JOIN できる

一方、商品カテゴリについては、  
`FactInternetSales` から `DimProductCategory` を直接参照することはできない

そのため商品カテゴリを取得するには、

1. **FactInternetSales → DimProduct**
2. **DimProduct → DimProductSubcategory**
3. **DimProductSubcategory → DimProductCategory**

という **複数回の JOIN** が必要になる

商品 Dimension がさらに別の Dimension に分割されているため、  
商品関連部分についてはスタースキーマよりも スノーフレークスキーマに近い構造 となっている

### 11.2 スタースキーマ

スタースキーマでは、Fact Table を中心として、  
**分析軸となる Dimension Table へ直接アクセスしやすい構造** を取る

例えば商品 Dimension を非正規化すると、以下のような構造にできる

```text
FactInternetSales
        │
        │ ProductKey
        ▼
DimProduct
├── ProductName
├── SubcategoryName
└── CategoryName
```

さらに販売分析全体では、以下のように Fact Table を中心に Dimension を配置できる

```text
                  DimProduct
                      │
                      │
DimDate ───── FactInternetSales ───── DimSalesTerritory
```

これにより、Fact Table から分析に必要な Dimension への JOIN 経路を単純化できる

### 11.3 Text2SQL への影響

今回構築する Business Insight Agent では、  
ユーザーの自然言語から AI Agent が SQL を生成する Text2SQL を利用する予定である

現在の構造で、

```text
「商品カテゴリ別の売上を集計して」
```

という要求を実現する場合、Agent は以下の JOIN 経路を理解する必要がある

```text
FactInternetSales
→ DimProduct
→ DimProductSubcategory
→ DimProductCategory
```

そのため Agent は、

- 使用するテーブル
- JOIN の順序
- JOIN Key
- 集計対象カラム
- GROUP BY

などを正しく判断する必要がある

さらに、

```text
「金曜日の商品カテゴリ別・国別売上を集計して」
```

といった複雑な要求では、

```text
DimDate
   ↑
   │
FactInternetSales → DimSalesTerritory
   │
   ▼
DimProduct
   │
   ▼
DimProductSubcategory
   │
   ▼
DimProductCategory
```

のように複数の JOIN 経路を正しく判断する必要がある

一方、スタースキーマによって JOIN 経路を単純化できれば、  
Agent が理解する必要のあるテーブル間の関係を減らすことができる

今後は、

1. 現在のデータ構造
2. スタースキーマ化したデータ構造

のそれぞれに対して同じ分析条件を Agent に与え、  
**生成される SQL や分析結果にどのような差が生じるかを検証する**

---

## 12. データ型について

現在の Glue Table では、初期検証を行いやすくするため、  
多くのカラムを `string` として定義している

例えば `salesamount` も `string` であるため、  
売上金額を合計する際には以下のように型変換を行う

```sql
CAST(f.salesamount AS DECIMAL(18, 4))
```

`CAST` は値のデータ型を変換する SQL の処理である

今回の場合、

```text
string
  ↓ CAST
decimal(18,4)
```

へ変換した後、`SUM` を実行している

```sql
SUM(CAST(f.salesamount AS DECIMAL(18, 4)))
```

今後スタースキーマ化する際には、テーブル構造だけではなく、

- 金額 → DECIMAL
- 数量 → INTEGER
- 日付 → DATE

など、**各カラムを用途に適したデータ型へ変更する**

これにより SQL を単純化し、  
**AI Agent が生成する SQL についても扱いやすいデータ構造** を目指す

---

## 13. まとめ

今回の実装・検証では以下を確認した

- Amazon S3 に AdventureWorks の販売データを配置
- Glue Data Catalog に6つのテーブルを定義
- CDK によるデータ分析基盤の IaC 化
- Athena から S3 上のデータを SQL で取得
- Fact Table と Dimension Table の JOIN
- 商品 → サブカテゴリ → カテゴリの JOIN
- 商品カテゴリ別の売上金額集計
- DimDate を利用した曜日による条件抽出
- DimSalesTerritory を利用した国別集計
- 複数 Dimension を組み合わせた販売データ分析
- CAST によるデータ型変換
- 現在の構造とスタースキーマの違い

今回の検証により、

```text
S3
 ↓
Glue Data Catalog
 ↓
Athena
 ↓
JOIN / WHERE / GROUP BY / SUM
 ↓
販売データ分析
```

までのデータ分析基盤を構築できた

また、AI Agent に Text2SQL を行わせる場合、  
モデルだけでなく **AI が理解しやすいデータ構造を設計することも重要** であると考えられる

---

## 14. 今後やること

Athena を利用したデータ分析基盤の構築と、  
SQL による基本的な分析の動作確認まで完了した

次のステップでは AgentCore Gateway を利用し、  
AI Agent が Athena に対して分析処理を実行できる仕組みを構築する

```text
Natural Language
        │
        ▼
AgentCore Runtime
        │
        ▼
AgentCore Gateway
        │
        ▼
Tool
        │
        ▼
Amazon Athena
```

これにより、

```text
ユーザー
「金曜日の国別売上を教えて」
        │
        ▼
AI Agent
        │
        │ SQL生成
        ▼
Athena
        │
        │ Query Result
        ▼
AI Agent
        │
        │ 自然言語による回答
        ▼
ユーザー
```

という分析フローの実現を目指す

その後、現在のデータ構造で Text2SQL の検証を行った上で、  
データ構造をスタースキーマ化する

```text
現在のデータ構造
        │
        │ Text2SQL 検証
        ▼
分析結果 / 生成SQL
        │
        ▼
スタースキーマ化
        │
        │ 同じ条件で再検証
        ▼
分析結果 / 生成SQL
```

同一の分析条件で比較することで、  
**データ構造の違いが AI Agent の Text2SQL の精度や SQL の複雑さにどのような影響を与えるか** を検証する

---
