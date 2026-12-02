import hashlib
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,UploadFile,File
from fastapi.responses import Response
from pydantic import BaseModel,Field
from app.dependencies import user,db
from app.services.vision import load,render,analyze_visual,supported
from app.services.providers import ProviderError
router=APIRouter()
class VisualQuestion(BaseModel):
    page:int=Field(default=1,ge=1,le=100)
    question:str=Field(min_length=1,max_length=4000)
    visual_consent:bool=False
    kind:Literal['question','table','invoice']='question'
@router.post('/api/documents/{did}/original')
def attach(did:int,file:UploadFile=File(...),uid:int=Depends(user)):
    data=file.file.read(10*1024*1024+1)
    if len(data)>10*1024*1024: raise HTTPException(413,'10 MB limit')
    with db() as c:
        row=c.execute('SELECT name,hash FROM documents WHERE owner=%s AND id=%s',(uid,did)).fetchone()
        if not row: raise HTTPException(404,'Document not found')
        if not supported(row['name']) or hashlib.sha256(data).hexdigest()!=row['hash']: raise HTTPException(400,'Upload the exact original PDF or image')
        c.execute('UPDATE documents SET original=%s WHERE owner=%s AND id=%s',(data,uid,did))
    return {'status':'attached'}
@router.get('/api/documents/{did}/visual/{page}')
def preview(did:int,page:int,uid:int=Depends(user)):
    try: return Response(render(*load(uid,did),page),media_type='image/jpeg',headers={'Cache-Control':'no-store'})
    except LookupError as e: raise HTTPException(404,str(e))
    except Exception: raise HTTPException(400,'Original or page unavailable')
@router.post('/api/documents/{did}/vision')
def vision(did:int,q:VisualQuestion,uid:int=Depends(user)):
    if not q.visual_consent: raise HTTPException(400,'Explicit cloud vision consent required')
    try: return analyze_visual(uid,did,q.page,q.question,q.kind)
    except LookupError as e: raise HTTPException(404,str(e))
    except ValueError as e: raise HTTPException(400,str(e))
    except ProviderError as e: raise HTTPException(502,str(e))
