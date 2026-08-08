<!-- omit in toc -->
# 07 Athena Data Platform

<!-- omit in toc -->
## 目次

- [1. 概要](#1-概要)
- [2. Architecture \& Data Flow](#2-architecture--data-flow)
- [3. AdventureWorks Dataset](#3-adventureworks-dataset)
- [4. CDK](#4-cdk)
- [5. S3 Layout](#5-s3-layout)
- [6. Glue Data Catalog](#6-glue-data-catalog)
- [7. Athena Query](#7-athena-query)
- [8. JOIN Verification](#8-join-verification)
- [9. Aggregate Query Verification](#9-aggregate-query-verification)
- [10. 現在のデータ構造とスタースキーマ](#10-現在のデータ構造とスタースキーマ)
- [11. データ型について](#11-データ型について)
- [12. まとめ](#12-まとめ)
- [13. 今後やること](#13-今後やること)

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

## 2. Architecture & Data Flow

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

現時点では、以下のテーブルを使用して商品カテゴリ別の分析まで検証する

- FactInternetSales
- DimProduct
- DimProductSubcategory
- DimProductCategory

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

## 8. JOIN Verification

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

## 9. Aggregate Query Verification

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

## 10. 現在のデータ構造とスタースキーマ

今回の検証を通して、現在利用している AdventureWorks の商品関連テーブルと、  
スタースキーマの構造には違いがあることを確認した

### 10.1 現在のデータ構造

現在の商品関連データは以下のような構造になっている

```text
FactInternetSales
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

`FactInternetSales` から `DimProductCategory` を直接参照することはできない

そのため商品カテゴリを取得するには、

1. **FactInternetSales → DimProduct**
2. **DimProduct → DimProductSubcategory**
3. **DimProductSubcategory → DimProductCategory**

という **複数回の JOIN** が必要になる

このように Dimension がさらに別の Dimension に分割されている構造は、  
スタースキーマよりもスノーフレークスキーマに近い構造となる

### 10.2 スタースキーマ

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

### 10.3 Text2SQL への影響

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

一方、スタースキーマによって JOIN 経路を単純化できれば、  
Agent が理解する必要のあるテーブル間の関係を減らすことができる

今後は、

1. 現在のデータ構造
2. スタースキーマ化したデータ構造

のそれぞれに対して同じ分析条件を Agent に与え、  
**生成される SQL や分析結果にどのような差が生じるかを検証する**

---

## 11. データ型について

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

## 12. まとめ

今回の実装・検証では以下を確認した

- Amazon S3 に AdventureWorks の販売データを配置
- Glue Data Catalog にテーブルを定義
- Athena から S3 上のデータを SQL で取得
- Fact Table と Dimension Table の JOIN
- 商品 → サブカテゴリ → カテゴリの JOIN
- 商品カテゴリ別の売上金額集計
- `CAST` によるデータ型変換
- 現在の構造とスタースキーマの違い

今回の検証により、

```text
S3
 ↓
Glue Data Catalog
 ↓
Athena
 ↓
SQL による販売データ分析
```

までのデータ分析基盤を構築できた

また、AI Agent に Text2SQL を行わせる場合、  
モデルだけでなく **AI が理解しやすいデータ構造を設計することも重要** であると考えられる

---

## 13. 今後やること

次のステップでは、まず分析可能な Dimension を追加する

- DimDate
- DimSalesTerritory

これにより、

- 商品カテゴリ別
- 期間別
- 地域別

といった複数軸で販売データを分析できる状態にする

その後 AgentCore Gateway を利用し、  
AI Agent が Athena に SQL を実行できる仕組みを構築する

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

さらに最終的には、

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

という比較を行い、  
**データ構造の違いが AI Agent の Text2SQL にどのような影響を与えるか** を検証する

---
