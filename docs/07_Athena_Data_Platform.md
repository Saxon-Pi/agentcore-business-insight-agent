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
- [9. まとめ](#9-まとめ)
- [10. 今後やること](#10-今後やること)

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

Athena は S3 上の CSV を直接分析するため、データベースサーバを用意する必要はない

---

## 3. AdventureWorks Dataset

今回使用したデータセットは以下となる  

| Table | Description | 
| --- | --- |
| FactInternetSales | 売上データ（Fact） |
| DimProduct | 商品マスタ | 
| DimProductSubcategory | 商品サブカテゴリ | 
| DimProductCategory | 商品カテゴリ | 
| DimDate | 日付マスタ | 
| DimSalesTerritory | 地域マスタ |

Fact テーブルと Dimension テーブルを組み合わせることで、  
カテゴリ別・地域別・期間別など様々な分析を行うことができる

---

## 4. CDK

今回は CDK を利用して以下のリソースを構築した

- Data Bucket
- Athena Query Result Bucket
- Glue Database
- Athena WorkGroup
- Glue Tables

データ分析基盤も Infrastructure as Code として管理している

---

## 5. S3 Layout

S3 上の CSV は以下のように保存しており、  
各フォルダが Glue Table と 1対1 に対応している

```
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

Athena はこのメタデータを利用して S3 上の CSV を SQL テーブルとして扱う

---

## 7. Athena Query

テーブル作成後は Athena から SQL を実行する

```sql
SELECT *
FROM fact_internet_sales
LIMIT 10;
```

正常にレコードが取得できれば、  
Glue Data Catalog と S3 の設定が正しく構成されている

![SQL実行結果](./images/07-02_fact_internet_sales.png)

---

## 8. JOIN Verification

AdventureWorks はスタースキーマで設計されている  

```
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

これにより商品カテゴリ別売上などを取得することができる  

（クエリによる検証は後ほど実施予定）

---

## 9. まとめ

- Athena は S3 を直接分析するサービス
- Glue Data Catalog はテーブル定義を保持する
- Fact / Dimension によるスタースキーマ構成
- CDK による分析基盤の IaC化が可能

---

## 10. 今後やること

次章では AgentCore Gateway を利用し、  
AI Agent が Athena に SQL を実行できるようにする

```
Natural Language
        │
        ▼
AgentCore Runtime
        │
        ▼
AgentCore Gateway
        │
        ▼
Tool Lambda
        │
        ▼
Amazon Athena
```

---
