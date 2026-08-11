from typing import Any

import boto3


glue = boto3.client("glue")

def lambda_handler(
    event: dict[str, Any],
    context: Any,
) -> dict[str, Any]:
    """
    Glue Data Catalog からテーブル一覧を取得する

    Args:
        event: database_name を含むリクエスト
        context: Lambda 実行コンテキスト

    Returns:
        Database 名とテーブル一覧
    """

    database_name = event.get("database_name")

    if not isinstance(database_name, str) or not database_name.strip():
        raise ValueError("database_name is required")

    database_name = database_name.strip()

    tables: list[str] = []
    next_token: str | None = None

    while True:
        params: dict[str, Any] = {
            "DatabaseName": database_name,
        }

        # Glueの get_tables() がページングされる可能性があるため next_token で対応
        if next_token:
            params["NextToken"] = next_token

        response = glue.get_tables(**params)

        tables.extend(
            table["Name"]
            for table in response.get("TableList", [])
        )

        next_token = response.get("NextToken")

        if not next_token:
            break

    return {
        "database": database_name,
        "tables": tables,
        "count": len(tables),
    }
