from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .auth import Principal, principal, require_role
from . import store


router = APIRouter(prefix="/skills", tags=["skills"])


class SkillVersionIn(BaseModel):
    skill_key: str
    version: str
    definition: dict


@router.post("")
async def create_skill_version(payload: SkillVersionIn, user: Principal = Depends(principal)):
    require_role(user, "developer")
    with store.connect() as db:
        db.execute(
            """
            insert into skill_version(tenant_id,skill_key,version,definition_json,created_by,created_at)
            values(?,?,?,?,?,?)
            """,
            (
                user.tenant_id,
                payload.skill_key,
                payload.version,
                store.dump(payload.definition),
                user.user_id,
                store.now(),
            ),
        )
    store.audit(user.tenant_id, user.user_id, "skill.version.create", payload.skill_key, payload.model_dump())
    return {"ok": True}


@router.get("/{skill_key}")
async def get_skill(skill_key: str, version: str | None = None, user: Principal = Depends(principal)):
    with store.connect() as db:
        if version:
            row = db.execute(
                "select * from skill_version where tenant_id=? and skill_key=? and version=?",
                (user.tenant_id, skill_key, version),
            ).fetchone()
        else:
            row = db.execute(
                "select * from skill_version where tenant_id=? and skill_key=? order by id desc limit 1",
                (user.tenant_id, skill_key),
            ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="skill not found")
    return {"skill_key": skill_key, "version": row["version"], "definition": store.load(row["definition_json"])}
