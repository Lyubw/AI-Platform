import math
import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .auth import Principal, principal
from . import store


router = APIRouter(prefix="/memory", tags=["memory"])


class MessageIn(BaseModel):
    conversation_id: str
    role: str
    content: str


class LongMemoryIn(BaseModel):
    memory_type: str = "profile"
    content: str
    summary: str | None = None
    importance: float = 0.5


class RecallIn(BaseModel):
    query: str
    limit: int = 5


def embed_text(text: str, size: int = 128) -> list[float]:
    vec = [0.0] * size
    for token in re.findall(r"[\w\u4e00-\u9fff]+", text.lower()):
        vec[hash(token) % size] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


@router.post("/short")
async def add_short_memory(payload: MessageIn, user: Principal = Depends(principal)):
    with store.connect() as db:
        db.execute(
            """
            insert into short_memory(tenant_id,user_id,conversation_id,role,content,created_at)
            values(?,?,?,?,?,?)
            """,
            (user.tenant_id, user.user_id, payload.conversation_id, payload.role, payload.content, store.now()),
        )
    return {"ok": True}


@router.get("/short/{conversation_id}")
async def list_short_memory(conversation_id: str, limit: int = 20, user: Principal = Depends(principal)):
    with store.connect() as db:
        rows = db.execute(
            """
            select role, content, created_at from short_memory
            where tenant_id=? and user_id=? and conversation_id=?
            order by id desc limit ?
            """,
            (user.tenant_id, user.user_id, conversation_id, limit),
        ).fetchall()
    return {"messages": [dict(r) for r in reversed(rows)]}


def compress_memory(text: str, max_chars: int = 600) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    return clean if len(clean) <= max_chars else clean[:max_chars] + "..."


@router.post("/long")
async def add_long_memory(payload: LongMemoryIn, user: Principal = Depends(principal)):
    summary = payload.summary or compress_memory(payload.content)
    embedding = embed_text(summary)
    with store.connect() as db:
        db.execute(
            """
            insert into long_memory(
              tenant_id,user_id,memory_type,content,summary,embedding_json,importance,created_at,updated_at
            ) values(?,?,?,?,?,?,?,?,?)
            """,
            (
                user.tenant_id,
                user.user_id,
                payload.memory_type,
                payload.content,
                summary,
                store.dump(embedding),
                payload.importance,
                store.now(),
                store.now(),
            ),
        )
    return {"ok": True, "summary": summary}


@router.post("/long/recall")
async def recall_long_memory(payload: RecallIn, user: Principal = Depends(principal)):
    query_vec = embed_text(payload.query)
    with store.connect() as db:
        rows = db.execute(
            "select id,memory_type,summary,content,embedding_json,importance from long_memory where tenant_id=? and user_id=?",
            (user.tenant_id, user.user_id),
        ).fetchall()

    scored: list[dict[str, Any]] = []
    for row in rows:
        score = cosine(query_vec, store.load(row["embedding_json"])) * (0.5 + row["importance"])
        scored.append({**dict(row), "score": round(score, 6)})

    scored.sort(key=lambda x: x["score"], reverse=True)
    for item in scored:
        item.pop("embedding_json", None)
    return {"memories": scored[: payload.limit]}


@router.post("/long/extract")
async def extract_from_messages(conversation_id: str, user: Principal = Depends(principal)):
    with store.connect() as db:
        rows = db.execute(
            """
            select role, content from short_memory
            where tenant_id=? and user_id=? and conversation_id=?
            order by id asc
            """,
            (user.tenant_id, user.user_id, conversation_id),
        ).fetchall()

    if not rows:
        raise HTTPException(status_code=404, detail="conversation not found")

    text = "\n".join(f"{r['role']}: {r['content']}" for r in rows[-20:])
    summary = compress_memory(text)
    return await add_long_memory(LongMemoryIn(memory_type="conversation", content=text, summary=summary), user)
