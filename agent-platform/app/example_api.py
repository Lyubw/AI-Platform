from fastapi import APIRouter, Request


router = APIRouter(prefix="/examples", tags=["examples"])


@router.post("/echo")
async def echo(request: Request):
    body = await request.json()
    return {"echo": body}
