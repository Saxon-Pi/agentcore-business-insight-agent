from typing import Any

import boto3


glue = boto3.client("glue")

def lambda_handler(
    event: dict[str, Any],
    context: Any,
) -> dict[str, Any]:
    """
    Glue Data Catalog から複数テーブルのスキーマを取得する

    Args:
        event: database_name と table_names を含むリクエスト
        context: Lambda 実行コンテキスト

    Returns:
        指定された各テーブルのカラム名とデータ型
    """

    database_name = event.get("database_name")
    table_names = event.get("table_names")

    if not isinstance(database_name, str) or not database_name.strip():
        raise ValueError("database_name is required")

    if not isinstance(table_names, list) or not table_names:
        raise ValueError("table_names must be a non-empty list")

    if not all(
        isinstance(table_name, str) and table_name.strip()
        for table_name in table_names
    ):
        raise ValueError("table_names must contain only non-empty strings")

    database_name = database_name.strip()

    tables = []

    for table_name in table_names:
        normalized_table_name = table_name.strip()

        response = glue.get_table(
            DatabaseName=database_name,
            Name=normalized_table_name,
        )

        table = response["Table"]

        columns = [
            {
                "name": column["Name"],
                "type": column["Type"],
            }
            for column in table["StorageDescriptor"].get("Columns", [])
        ]

        tables.append(
            {
                "name": normalized_table_name,
                "columns": columns,
            }
        )

    return {
        "database": database_name,
        "tables": tables,
        "count": len(tables),
    }
