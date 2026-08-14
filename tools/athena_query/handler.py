import os
import time
from typing import Any

import boto3


ATHENA_DATABASE = os.environ["ATHENA_DATABASE"]
ATHENA_WORKGROUP = os.environ["ATHENA_WORKGROUP"]

athena = boto3.client("athena")


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Athena に SELECT クエリを実行し、結果を返す"""

    sql = event.get("sql")

    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("sql is required")

    normalized_sql = sql.strip()
    lower_sql = normalized_sql.lower()
    
    # SELECT または CTE から始まるクエリのみ許可
    if not lower_sql.startswith(("select", "with")):
        raise ValueError("Only SELECT queries are allowed")
    
    # 読み取り専用 Tool とするため更新系SQL を拒否
    forbidden_keywords = (
        "insert",
        "update",
        "delete",
        "drop",
        "alter",
        "create",
        "truncate",
        "merge",
        "unload",
    )

    if any(keyword in lower_sql for keyword in forbidden_keywords):
        raise ValueError("Only read-only queries are allowed")

    response = athena.start_query_execution(
        QueryString=normalized_sql,
        QueryExecutionContext={
            "Database": ATHENA_DATABASE,
        },
        WorkGroup=ATHENA_WORKGROUP,
    )

    query_execution_id = response["QueryExecutionId"]

    _wait_for_query(query_execution_id)

    result = athena.get_query_results(
        QueryExecutionId=query_execution_id,
    )

    return _format_result(result)


def _wait_for_query(query_execution_id: str) -> None:
    """Athena Query が完了するまで待機する"""

    while True:
        response = athena.get_query_execution(
            QueryExecutionId=query_execution_id,
        )

        status = response["QueryExecution"]["Status"]["State"]

        if status == "SUCCEEDED":
            return

        if status in {"FAILED", "CANCELLED"}:
            reason = response["QueryExecution"]["Status"].get(
                "StateChangeReason",
                "Unknown error",
            )
            raise RuntimeError(
                f"Athena query {status.lower()}: {reason}"
            )

        time.sleep(1)


def _format_result(result: dict[str, Any]) -> dict[str, Any]:
    """Athena のレスポンスを扱いやすい JSON に変換する"""

    """
    出力例: 
    {
        "columns": [
            "category",
            "total_sales"
        ],
        "rows": [
            {
            "category": "Bikes",
            "total_sales": "28318144.6507"
            }
        ],
        "count": 1
    }
    """
    result_set = result["ResultSet"]

    columns = [
        column["Name"]
        for column in result_set["ResultSetMetadata"]["ColumnInfo"]
    ]

    raw_rows = result_set["Rows"]

    # Athena の先頭行には通常カラム名が含まれるため除外
    data_rows = raw_rows[1:]

    rows = []

    for row in data_rows:
        values = [
            item.get("VarCharValue")
            for item in row.get("Data", [])
        ]

        rows.append(
            dict(zip(columns, values))
        )

    return {
        "columns": columns,
        "rows": rows,
        "count": len(rows),
    }
