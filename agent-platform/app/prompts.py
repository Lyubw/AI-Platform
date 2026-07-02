import re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .auth import Principal, principal, require_role
from . import store


router = APIRouter(prefix="/prompts", tags=["prompts"])


class PromptVersionIn(BaseModel):
    prompt_key: str
    version: str
    template: str
    metadata: dict = {}


class RenderIn(BaseModel):
    variables: dict
    version: str | None = None


def render_template(template: str, variables: dict) -> str:
    def replace(match: re.Match) -> str:
        key = match.group(1).strip()
        return str(variables.get(key, ""))

    return re.sub(r"\{\{\s*([a-zA-Z0-9_.-]+)\s*\}\}", replace, template)


@router.post("")
async def create_prompt_version(payload: PromptVersionIn, user: Principal = Depends(principal)):
    require_role(user, "developer")
    with store.connect() as db:
        db.execute(
            """
            insert into prompt_version(tenant_id,prompt_key,version,template,metadata_json,created_by,created_at)
            values(?,?,?,?,?,?,?)
            """,
            (
                user.tenant_id,
                payload.prompt_key,
                payload.version,
                payload.template,
                store.dump(payload.metadata),
                user.user_id,
                store.now(),
            ),
        )
    store.audit(user.tenant_id, user.user_id, "prompt.version.create", payload.prompt_key, payload.model_dump())
    return {"ok": True}


@router.post("/{prompt_key}/render")
async def render_prompt(prompt_key: str, payload: RenderIn, user: Principal = Depends(principal)):
    with store.connect() as db:
        if payload.version:
            row = db.execute(
                "select * from prompt_version where tenant_id=? and prompt_key=? and version=?",
                (user.tenant_id, prompt_key, payload.version),
            ).fetchone()
        else:
            row = db.execute(
                "select * from prompt_version where tenant_id=? and prompt_key=? order by id desc limit 1",
                (user.tenant_id, prompt_key),
            ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="prompt not found")
    return {
        "prompt_key": prompt_key,
        "version": row["version"],
        "text": render_template(row["template"], payload.variables),
    }
