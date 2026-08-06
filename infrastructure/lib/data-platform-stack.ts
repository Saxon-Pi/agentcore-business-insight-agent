import {
  CfnOutput,
  Duration,
  RemovalPolicy,
  Stack,
  StackProps,
  aws_athena as athena,
  aws_glue as glue,
  aws_s3 as s3,
} from "aws-cdk-lib";
import { Construct } from "constructs";

export class DataPlatformStack extends Stack {
  constructor(scope: Construct, id: string, props?: StackProps) {
    super(scope, id, props);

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

    // Glue Data Catalog
    new glue.CfnDatabase(this, "Database", {
      catalogId: this.account,
      databaseInput: {
        name: "business_insight",
        description:
          "Business Insight Agent analytics database",
      },
    });

    // Athena ワークグループ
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
  }
}
