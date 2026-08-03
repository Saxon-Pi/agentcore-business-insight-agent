"""
アプリケーションの設定値を管理する
"""

from dotenv import load_dotenv
import os

load_dotenv()

AWS_REGION = os.getenv(
    "AWS_REGION",
    "ap-northeast-1",
)

AGENTCORE_RUNTIME_ARN = os.environ[
    "AGENTCORE_RUNTIME_ARN"
]
