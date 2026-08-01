from fastapi import FastAPI

# /docs を自動生成
app = FastAPI(
    title="AI Business Insight Agent API",
    version="0.1.0",
)


@app.get("/greeting")
def greeting() -> dict[str, str]:
    return {"message": "Hello!"}
