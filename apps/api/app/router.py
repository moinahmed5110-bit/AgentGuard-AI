import secrets
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response

from .config import settings

app = FastAPI(title="AgentGuard Model Router", version="0.1.0")


def proxy_key() -> str:
    path: Path = settings.router_proxy_key_file
    if path.exists():
        key = path.read_text(encoding="utf-8").strip()
        if key:
            return key
    key = secrets.token_urlsafe(32)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(key, encoding="utf-8")
    return key


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "upstream": settings.router_upstream_base_url,
        "model": settings.openai_model,
    }


@app.post("/v1/chat/completions")
async def chat_completions(request: Request) -> Response:
    authorization = request.headers.get("authorization", "")
    if authorization != f"Bearer {proxy_key()}":
        raise HTTPException(status_code=401, detail="Invalid router credential")
    if not settings.command_code_api_key:
        raise HTTPException(status_code=503, detail="Upstream API key is not configured")

    body = await request.body()
    async with httpx.AsyncClient(timeout=60) as client:
        upstream = await client.post(
            f"{settings.router_upstream_base_url}/chat/completions",
            content=body,
            headers={
                "Authorization": f"Bearer {settings.command_code_api_key}",
                "Content-Type": "application/json",
            },
        )
    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        media_type=upstream.headers.get("content-type", "application/json"),
    )
