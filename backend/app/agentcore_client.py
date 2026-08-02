"""
Amazon Bedrock AgentCore Runtime との通信を担当するクライアント

処理の流れ: 
invoke(session_id, message)
        ↓
{"prompt": message} を JSON化
        ↓
UTF-8のbytes へ変換
        ↓
invoke_agent_runtime()
        ↓
StreamingBody を read()
        ↓
bytes → str → dict
        ↓
message を取り出して返す
"""

import json
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError


class AgentCoreInvocationError(Exception):
    """AgentCore Runtime の呼び出しに失敗した場合の例外"""


class AgentCoreClient:
    """AgentCore Runtime を呼び出すクライアント"""

    def __init__(
        self,
        runtime_arn: str,
        region_name: str = "ap-northeast-1",
    ) -> None:
        self._runtime_arn = runtime_arn
        self._client = boto3.client(
            "bedrock-agentcore",
            region_name=region_name,
        )

    def invoke(
        self,
        session_id: str,
        message: str,
    ) -> str:
        """AgentCore Runtime に Message を送信し、回答を返す"""
        # invoke_agent_runtime() の payload は、
        # 文字列ではなくバイナリデータを受け取るためエンコード
        payload = json.dumps(
            {"prompt": message},
            ensure_ascii=False,
        ).encode("utf-8")

        try:
            response = self._client.invoke_agent_runtime(
                agentRuntimeArn=self._runtime_arn,
                runtimeSessionId=session_id,
                contentType="application/json",
                accept="application/json",
                payload=payload,
            )

            response_data = self._read_json_response(response)

        except (ClientError, BotoCoreError, OSError, ValueError) as error:
            raise AgentCoreInvocationError(
                "AgentCore Runtime の呼び出しに失敗しました。"
            ) from error

        answer = response_data.get("message")

        if not isinstance(answer, str):
            raise AgentCoreInvocationError(
                "AgentCore Runtime の Response に message がありません。"
            )

        return answer

    @staticmethod
    def _read_json_response(response: dict[str, Any]) -> dict[str, Any]:
        """StreamingBody から JSON Response を読み取る"""

        response_body = response.get("response")

        if response_body is None:
            raise AgentCoreInvocationError(
                "AgentCore Runtime の Response Body がありません。"
            )

        body_bytes = response_body.read()
        body_text = body_bytes.decode("utf-8")
        body_json = json.loads(body_text)

        if not isinstance(body_json, dict):
            raise AgentCoreInvocationError(
                "AgentCore Runtime の Response が JSON オブジェクトではありません。"
            )

        return body_json
