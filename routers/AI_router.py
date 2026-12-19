"""阿里云百炼（DashScope）OpenAI 兼容接口封装。

RAG 项目里这一层只负责“调模型”：检索、重排、拼上下文都在调用方完成，
所以 /chat 接收的是完整的 messages 列表，而不是单个 question 字符串。
"""

import json
import os
from typing import AsyncIterator, Literal

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from utils.auth import get_current_user

load_dotenv()

BASE_URL = os.getenv(
    "DEEPSEEK_BASE_URL", "https://api.deepseek.com"
)
CHAT_MODEL = os.getenv("CHAT_MODEL", "deepseek-chat")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
API_KEY = os.getenv("DEEPSEEK_API_KEY")

# 全局复用一个连接池：RAG 一次问答会多次调用模型，每次新建 client 都要重做 TCP/TLS 握手
client = httpx.AsyncClient(
    base_url=BASE_URL,
    timeout=httpx.Timeout(60.0, connect=10.0),
)

# 本地 Ollama 向量化客户端
EMBED_BASE_URL = "http://localhost:11434/v1"
embed_client = httpx.AsyncClient(
    base_url=EMBED_BASE_URL,
    timeout=httpx.Timeout(timeout=60.0, connect=10.0),
)

router = APIRouter(
    prefix="/api/ai",
    tags=["AI"],
    dependencies=[Depends(get_current_user)],
)


async def close_client() -> None:
    """在 FastAPI 的 lifespan / shutdown 中调用，释放连接池。"""
    await client.aclose()


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    # RAG 场景把检索到的文档拼进 system 或第一条 user 消息即可，这里不做限制
    messages: list[ChatMessage] = Field(min_length=1)
    temperature: float = Field(default=0.7, ge=0, le=2)


class EmbedRequest(BaseModel):
    texts: list[str] = Field(min_length=1)


def _headers() -> dict[str, str]:
    if not API_KEY:
        raise HTTPException(status_code=500, detail="未配置 DASHSCOPE_API_KEY，请写入 .env")
    return {"Authorization": f"Bearer {API_KEY}"}


async def _post(path: str, payload: dict, use_local: bool = False) -> dict:
    """同步型调用共用的请求 + 错误翻译，避免每个接口重复 try/except。"""
    http_client = embed_client if use_local else client
    try:
        resp = await http_client.post(path, headers=_headers(), json=payload)
        resp.raise_for_status()
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="大模型响应超时，请稍后再试") from exc
    except httpx.HTTPStatusError as exc:
        # 额度不足、模型名写错、参数非法等原因都在响应体里，必须带出来才能排查
        detail = exc.response.text[:300]
        raise HTTPException(
            status_code=502,
            detail=f"AI 服务返回 {exc.response.status_code}: {detail}",
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"无法连接 AI 服务: {exc}") from exc
    return resp.json()


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("/chat")
async def chat(req: ChatRequest):
    data = await _post(
        "/chat/completions",
        {
            "model": CHAT_MODEL,
            "messages": [m.model_dump() for m in req.messages],
            "temperature": req.temperature,
        },
    )
    return {
        "code": 200,
        "data": data["choices"][0]["message"]["content"],
        "usage": data.get("usage"),
    }


@router.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    # 先校验 Key：在流开始后再抛 HTTPException 拿不到正常错误响应
    headers = _headers()

    async def sse() -> AsyncIterator[str]:
        try:
            async with client.stream(
                "POST",
                "/chat/completions",
                headers=headers,
                json={
                    "model": CHAT_MODEL,
                    "messages": [m.model_dump() for m in req.messages],
                    "temperature": req.temperature,
                    "stream": True,
                },
            ) as resp:
                if resp.status_code != 200:
                    body = (await resp.aread()).decode("utf-8", "replace")[:300]
                    yield _sse({"error": f"AI 服务返回 {resp.status_code}: {body}"})
                    return
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    chunk = line[5:].strip()
                    if chunk == "[DONE]":
                        break
                    try:
                        delta = json.loads(chunk)["choices"][0]["delta"].get("content")
                    except (KeyError, IndexError, json.JSONDecodeError):
                        continue
                    if delta:
                        yield _sse({"delta": delta})
        except httpx.TimeoutException:
            yield _sse({"error": "大模型响应超时"})
        except httpx.HTTPError as exc:
            yield _sse({"error": f"调用 AI 失败: {exc}"})
        yield "data: [DONE]\n\n"

    return StreamingResponse(sse(), media_type="text/event-stream")


@router.post("/embed")
async def embed(req: EmbedRequest):
    """给向量库建索引用：文本进、向量出。"""
    data = await _post("/embeddings", {"model": EMBED_MODEL, "input": req.texts}, use_local=True)
    # 百炼不保证返回顺序与输入一致，按 index 排序后再拼回去
    items = sorted(data["data"], key=lambda item: item.get("index", 0))
    return {
        "code": 200,
        "data": [item["embedding"] for item in items],
        "usage": data.get("usage"),
    }
