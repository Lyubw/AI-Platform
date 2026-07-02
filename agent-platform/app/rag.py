from fastapi import APIRouter, Depends
from pydantic import BaseModel

from .auth import Principal, principal
from . import store
from .memory import embed_text, cosine


router = APIRouter(prefix="/rag", tags=["rag"])


class IngestIn(BaseModel):
    kb_id: str
    doc_id: str
    text: str
    metadata: dict = {}
    chunk_size: int = 800
    overlap: int = 120


class SearchIn(BaseModel):
    kb_id: str
    query: str
    top_k: int = 8


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(0, end - overlap)
    return chunks


@router.post("/ingest")
async def ingest(payload: IngestIn, user: Principal = Depends(principal)):
    chunks = chunk_text(payload.text, payload.chunk_size, payload.overlap)
    with store.connect() as db:
        for idx, chunk in enumerate(chunks):
            db.execute(
                """
                insert into rag_chunk(tenant_id,kb_id,doc_id,chunk_no,content,embedding_json,metadata_json,created_at)
                values(?,?,?,?,?,?,?,?)
                """,
                (
                    user.tenant_id,
                    payload.kb_id,
                    payload.doc_id,
                    idx,
                    chunk,
                    store.dump(embed_text(chunk)),
                    store.dump(payload.metadata),
                    store.now(),
                ),
            )
    return {"ok": True, "chunks": len(chunks)}


@router.post("/search")
async def search(payload: SearchIn, user: Principal = Depends(principal)):
    query_vec = embed_text(payload.query)
    with store.connect() as db:
        rows = db.execute(
            "select doc_id,chunk_no,content,embedding_json,metadata_json from rag_chunk where tenant_id=? and kb_id=?",
            (user.tenant_id, payload.kb_id),
        ).fetchall()

    hits = []
    for row in rows:
        score = cosine(query_vec, store.load(row["embedding_json"]))
        hits.append({
            "doc_id": row["doc_id"],
            "chunk_no": row["chunk_no"],
            "content": row["content"],
            "score": round(score, 6),
            "metadata": store.load(row["metadata_json"]),
        })

    hits.sort(key=lambda x: x["score"], reverse=True)
    return {"hits": hits[: payload.top_k]}
