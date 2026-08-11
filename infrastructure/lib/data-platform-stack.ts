import * as path from "path";

import {
  CfnOutput,
  Duration,
  RemovalPolicy,
  Stack,
  StackProps,
  aws_athena as athena,
  aws_glue as glue,
  aws_s3 as s3,
  aws_iam as iam,
  aws_lambda as lambda,
} from "aws-cdk-lib";
import { Construct } from "constructs";

export class DataPlatformStack extends Stack {
  constructor(scope: Construct, id: string, props?: StackProps) {
    super(scope, id, props);

    // =====================================================
    // S3 Bucket
    // =====================================================

    /*
    データ格納用 Bucket
    格納データ: AdventureWorks Data Warehouse
    https://github.com/microsoft/sql-server-samples/tree/master/samples/databases/adventure-works/data-warehouse-install-script
    
    上記データを Bucket に手動アップロードする
    s3://<data-bucket>/
    └── raw/
        ├── dim_product/
        │   └── DimProduct.csv
        ├── dim_product_category/
        │   └── DimProductCategory.csv
        ├── dim_product_subcategory/
        │   └── DimProductSubcategory.csv
        ├── dim_date/
        │   └── DimDate.csv
        ├── dim_sales_territory/
        │   └── DimSalesTerritory.csv
        └── fact_internet_sales/
            └── FactInternetSales.csv
    */
    const dataBucket = new s3.Bucket(this, "DataBucket", {
      encryption: s3.BucketEncryption.S3_MANAGED,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      removalPolicy: RemovalPolicy.RETAIN,
    });

    // クエリ結果格納用 Bucket
    const queryResultsBucket = new s3.Bucket(
      this,
      "QueryResultsBucket",
      {
        encryption: s3.BucketEncryption.S3_MANAGED,
        blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
        lifecycleRules: [
          {
            expiration: Duration.days(7),
          },
        ],
        removalPolicy: RemovalPolicy.DESTROY,
        autoDeleteObjects: true,
      },
    );

    // =====================================================
    // Glue
    // =====================================================

    // Glue Data Catalog
    const database = new glue.CfnDatabase(this, "Database", {
      catalogId: this.account,
      databaseInput: {
        name: "business_insight",
        description:
          "Business Insight Agent analytics database",
      },
    });

    // Tables
    // S3 に CSV データを格納後に作成すること

    // fact_internet_sales
    const factInternetSalesTable = new glue.CfnTable(
      this,
      "FactInternetSalesTable",
      {
        catalogId: this.account,
        databaseName: database.ref,
        tableInput: {
          name: "fact_internet_sales",
          description: "AdventureWorks FactInternetSales",
          tableType: "EXTERNAL_TABLE",
          parameters: {
            classification: "csv",
          },
          storageDescriptor: {
            location: `s3://${dataBucket.bucketName}/raw/fact_internet_sales/`,
            inputFormat:
              "org.apache.hadoop.mapred.TextInputFormat",
            outputFormat:
              "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat",
            serdeInfo: {
              serializationLibrary:
                "org.apache.hadoop.hive.serde2.lazy.LazySimpleSerDe",
              parameters: {
                "field.delim": "|",
              },
            },
            columns: [
              { name: "productkey", type: "string" },
              { name: "orderdatekey", type: "string" },
              { name: "duedatekey", type: "string" },
              { name: "shipdatekey", type: "string" },
              { name: "customerkey", type: "string" },
              { name: "promotionkey", type: "string" },
              { name: "currencykey", type: "string" },
              { name: "salesterritorykey", type: "string" },
              { name: "salesordernumber", type: "string" },
              { name: "salesorderlinenumber", type: "string" },
              { name: "revisionnumber", type: "string" },
              { name: "orderquantity", type: "string" },
              { name: "unitprice", type: "string" },
              { name: "extendedamount", type: "string" },
              { name: "unitpricediscountpct", type: "string" },
              { name: "discountamount", type: "string" },
              { name: "productstandardcost", type: "string" },
              { name: "totalproductcost", type: "string" },
              { name: "salesamount", type: "string" },
              { name: "taxamt", type: "string" },
              { name: "freight", type: "string" },
              { name: "carriertrackingnumber", type: "string" },
              { name: "customerponumber", type: "string" },
              { name: "orderdate", type: "string" },
              { name: "duedate", type: "string" },
              { name: "shipdate", type: "string" },
            ],
          },
        },
      },
    );

    // dim_product_category
    new glue.CfnTable(this, "DimProductCategoryTable", {
      catalogId: this.account,
      databaseName: database.ref,
      tableInput: {
        name: "dim_product_category",
        description: "AdventureWorks DimProductCategory",
        tableType: "EXTERNAL_TABLE",
        parameters: {
          classification: "csv",
        },
        storageDescriptor: {
          location: `s3://${dataBucket.bucketName}/raw/dim_product_category/`,
          inputFormat: "org.apache.hadoop.mapred.TextInputFormat",
          outputFormat:
            "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat",
          serdeInfo: {
            serializationLibrary:
              "org.apache.hadoop.hive.serde2.lazy.LazySimpleSerDe",
            parameters: {
              "field.delim": "|",
            },
          },
          columns: [
            { name: "productcategorykey", type: "string" },
            { name: "productcategoryalternatekey", type: "string" },
            { name: "englishproductcategoryname", type: "string" },
            { name: "spanishproductcategoryname", type: "string" },
            { name: "frenchproductcategoryname", type: "string" },
          ],
        },
      },
    });

    // dim_product
    new glue.CfnTable(this, "DimProductTable", {
      catalogId: this.account,
      databaseName: database.ref,
      tableInput: {
        name: "dim_product",
        description: "AdventureWorks DimProduct",
        tableType: "EXTERNAL_TABLE",
        parameters: {
          classification: "csv",
        },
        storageDescriptor: {
          location: `s3://${dataBucket.bucketName}/raw/dim_product/`,
          inputFormat: "org.apache.hadoop.mapred.TextInputFormat",
          outputFormat:
            "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat",
          serdeInfo: {
            serializationLibrary:
              "org.apache.hadoop.hive.serde2.lazy.LazySimpleSerDe",
            parameters: {
              "field.delim": "|",
            },
          },
          columns: [
            { name: "productkey", type: "string" },
            { name: "productalternatekey", type: "string" },
            { name: "productsubcategorykey", type: "string" },
            { name: "weightunitmeasurecode", type: "string" },
            { name: "sizeunitmeasurecode", type: "string" },
            { name: "englishproductname", type: "string" },
            { name: "spanishproductname", type: "string" },
            { name: "frenchproductname", type: "string" },
            { name: "standardcost", type: "string" },
            { name: "finishedgoodsflag", type: "string" },
            { name: "color", type: "string" },
            { name: "safetystocklevel", type: "string" },
            { name: "reorderpoint", type: "string" },
            { name: "listprice", type: "string" },
            { name: "size", type: "string" },
            { name: "sizerange", type: "string" },
            { name: "weight", type: "string" },
            { name: "daystomanufacture", type: "string" },
            { name: "productline", type: "string" },
            { name: "dealerprice", type: "string" },
            { name: "class", type: "string" },
            { name: "style", type: "string" },
            { name: "modelname", type: "string" },
            { name: "largephoto", type: "string" },
            { name: "englishdescription", type: "string" },
            { name: "frenchdescription", type: "string" },
            { name: "chinesedescription", type: "string" },
            { name: "arabicdescription", type: "string" },
            { name: "hebrewdescription", type: "string" },
            { name: "thaidescription", type: "string" },
            { name: "germandescription", type: "string" },
            { name: "japanesedescription", type: "string" },
            { name: "turkishdescription", type: "string" },
            { name: "startdate", type: "string" },
            { name: "enddate", type: "string" },
            { name: "status", type: "string" },
          ],
        },
      },
    });

    // dim_product_subcategory
    new glue.CfnTable(this, "DimProductSubcategoryTable", {
      catalogId: this.account,
      databaseName: database.ref,
      tableInput: {
        name: "dim_product_subcategory",
        description: "AdventureWorks DimProductSubcategory",
        tableType: "EXTERNAL_TABLE",
        parameters: {
          classification: "csv",
        },
        storageDescriptor: {
          location:
            `s3://${dataBucket.bucketName}/raw/dim_product_subcategory/`,
          inputFormat: "org.apache.hadoop.mapred.TextInputFormat",
          outputFormat:
            "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat",
          serdeInfo: {
            serializationLibrary:
              "org.apache.hadoop.hive.serde2.lazy.LazySimpleSerDe",
            parameters: {
              "field.delim": "|",
            },
          },
          columns: [
            { name: "productsubcategorykey", type: "string" },
            { name: "productsubcategoryalternatekey", type: "string" },
            { name: "englishproductsubcategoryname", type: "string" },
            { name: "spanishproductsubcategoryname", type: "string" },
            { name: "frenchproductsubcategoryname", type: "string" },
            { name: "productcategorykey", type: "string" },
          ],
        },
      },
    });

    // dim_date
    new glue.CfnTable(this, "DimDateTable", {
      catalogId: this.account,
      databaseName: database.ref,
      tableInput: {
        name: "dim_date",
        description: "AdventureWorks DimDate",
        tableType: "EXTERNAL_TABLE",
        parameters: {
          classification: "csv",
        },
        storageDescriptor: {
          location: `s3://${dataBucket.bucketName}/raw/dim_date/`,
          inputFormat:
            "org.apache.hadoop.mapred.TextInputFormat",
          outputFormat:
            "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat",
          serdeInfo: {
            serializationLibrary:
              "org.apache.hadoop.hive.serde2.lazy.LazySimpleSerDe",
            parameters: {
              "field.delim": "|",
            },
          },
          columns: [
            { name: "datekey", type: "string" },
            { name: "fulldatealternatekey", type: "string" },
            { name: "daynumberofweek", type: "string" },
            { name: "englishdaynameofweek", type: "string" },
            { name: "spanishdaynameofweek", type: "string" },
            { name: "frenchdaynameofweek", type: "string" },
            { name: "daynumberofmonth", type: "string" },
            { name: "daynumberofyear", type: "string" },
            { name: "weeknumberofyear", type: "string" },
            { name: "englishmonthname", type: "string" },
            { name: "spanishmonthname", type: "string" },
            { name: "frenchmonthname", type: "string" },
            { name: "monthnumberofyear", type: "string" },
            { name: "calendarquarter", type: "string" },
            { name: "calendaryear", type: "string" },
            { name: "calendarsemester", type: "string" },
            { name: "fiscalquarter", type: "string" },
            { name: "fiscalyear", type: "string" },
            { name: "fiscalsemester", type: "string" },
          ],
        },
      },
    });

    // dim_sales_territory
    new glue.CfnTable(this, "DimSalesTerritoryTable", {
      catalogId: this.account,
      databaseName: database.ref,
      tableInput: {
        name: "dim_sales_territory",
        description: "AdventureWorks DimSalesTerritory",
        tableType: "EXTERNAL_TABLE",
        parameters: {
          classification: "csv",
        },
        storageDescriptor: {
          location:
            `s3://${dataBucket.bucketName}/raw/dim_sales_territory/`,
          inputFormat:
            "org.apache.hadoop.mapred.TextInputFormat",
          outputFormat:
            "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat",
          serdeInfo: {
            serializationLibrary:
              "org.apache.hadoop.hive.serde2.lazy.LazySimpleSerDe",
            parameters: {
              "field.delim": "|",
            },
          },
          columns: [
            { name: "salesterritorykey", type: "string" },
            {
              name: "salesterritoryalternatekey",
              type: "string",
            },
            { name: "salesterritoryregion", type: "string" },
            { name: "salesterritorycountry", type: "string" },
            { name: "salesterritorygroup", type: "string" },
            { name: "salesterritoryimage", type: "string" },
          ],
        },
      },
    });

    // =====================================================
    // Athena
    // =====================================================

    //  ワークグループ
    new athena.CfnWorkGroup(this, "WorkGroup", {
      name: "business-insight",
      state: "ENABLED",
      recursiveDeleteOption: true,
      workGroupConfiguration: {
        enforceWorkGroupConfiguration: true,
        resultConfiguration: {
          outputLocation:
            `s3://${queryResultsBucket.bucketName}/results/`,
        },
      },
    });

    new CfnOutput(this, "DataBucketName", {
      value: dataBucket.bucketName,
    });

    new CfnOutput(this, "QueryResultsBucketName", {
      value: queryResultsBucket.bucketName,
    });

    // =====================================================
    // Lambda (Athenaクエリ実行ツール)
    // =====================================================

    const athenaQueryFunction = new lambda.Function(
      this,
      "AthenaQueryFunction",
      {
        runtime: lambda.Runtime.PYTHON_3_12,
        handler: "handler.lambda_handler",
        code: lambda.Code.fromAsset(
          path.join(__dirname, "../../tools/athena_query"),
        ),
        timeout: Duration.seconds(30),
        environment: {
          ATHENA_DATABASE: database.ref,
          ATHENA_WORKGROUP: "business-insight",
        },
      },
    );

    // Athena 実行権限
    athenaQueryFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: [
          "athena:StartQueryExecution",
          "athena:GetQueryExecution",
          "athena:GetQueryResults",
        ],
        resources: ["*"],
      }),
    );

    // Glue Data Catalog
    athenaQueryFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: [
          "glue:GetDatabase",
          "glue:GetDatabases",
          "glue:GetTable",
          "glue:GetTables",
          "glue:GetPartitions",
        ],
        resources: ["*"],
      }),
    );

    // S3 Bucket
    dataBucket.grantRead(athenaQueryFunction);
    queryResultsBucket.grantReadWrite(athenaQueryFunction);

    // =====================================================
    // Lambda (テーブル一覧取得ツール)
    // =====================================================
    
    const listDatabaseTablesFunction = new lambda.Function(
      this,
      "ListDatabaseTablesFunction",
      {
        runtime: lambda.Runtime.PYTHON_3_12,
        handler: "handler.lambda_handler",
        code: lambda.Code.fromAsset(
          path.join(__dirname, "../../tools/list_database_tables"),
        ),
        timeout: Duration.seconds(30),
      },
    );

    listDatabaseTablesFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: [
          "glue:GetTables",
        ],
        resources: ["*"],
      }),
    );

    // =====================================================
    // Lambda (スキーマ取得ツール)
    // =====================================================

    const getDatabaseSchemasFunction = new lambda.Function(
      this,
      "GetDatabaseSchemasFunction",
      {
        runtime: lambda.Runtime.PYTHON_3_12,
        handler: "handler.lambda_handler",
        code: lambda.Code.fromAsset(
          path.join(__dirname, "../../tools/get_database_schemas"),
        ),
        timeout: Duration.seconds(30),
      },
    );

    getDatabaseSchemasFunction.addToRolePolicy(
      new iam.PolicyStatement({
        actions: [
          "glue:GetTable",
        ],
        resources: ["*"],
      }),
    );

  }
}
