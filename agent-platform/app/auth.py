from dataclasses import dataclass
from fastapi import Header, HTTPException


@dataclass(frozen=True)
class Principal:
    tenant_id: str
    user_id: str
    roles: set[str]

    def has_role(self, role: str) -> bool:
        return role in self.roles or "platform_admin" in self.roles


async def principal(
    x_tenant_id: str = Header(default="default"),
    x_user_id: str = Header(default="anonymous"),
    x_roles: str = Header(default="developer"),
) -> Principal:
    roles = {r.strip() for r in x_roles.split(",") if r.strip()}
    return Principal(tenant_id=x_tenant_id, user_id=x_user_id, roles=roles)


def require_role(user: Principal, role: str) -> None:
    if not user.has_role(role):
        raise HTTPException(status_code=403, detail=f"missing role: {role}")
