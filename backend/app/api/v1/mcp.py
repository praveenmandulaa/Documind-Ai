from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from app.dependencies import user
from app.mcp_tools.client import request
router=APIRouter()
class Invocation(BaseModel):
    name:str=Field(max_length=80)
    arguments:dict=Field(default_factory=dict)
    visual_consent:bool=False
@router.get("/api/mcp/tools")
async def tools(uid:int=Depends(user)):
    try: return await request(uid)
    except Exception: raise HTTPException(502,"MCP discovery failed")
@router.post("/api/mcp/invoke")
async def invoke(body:Invocation,uid:int=Depends(user)):
    if body.name=="analyze_visual_page" and not body.visual_consent: raise HTTPException(400,"Explicit cloud vision consent required")
    if len(str(body.arguments))>10000: raise HTTPException(400,"Arguments too large")
    try: return await request(uid,body.name,body.arguments,visual_consent=True) if body.name=="analyze_visual_page" else await request(uid,body.name,body.arguments)
    except ValueError as e: raise HTTPException(400,str(e))
    except Exception: raise HTTPException(502,"MCP invocation failed")
