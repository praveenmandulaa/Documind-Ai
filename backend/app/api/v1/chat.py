import json,time, httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import Field
from sqlalchemy import text
from app.dependencies import user, model, Question, prompt
from app.db.session import engine
from app.services.providers import stream, DEFAULTS
router=APIRouter()
class Chat(Question):
    conversation_id:int|None=None
    model_name:str|None=Field(default=None,max_length=150)
def query(sql,**params):
    with engine().begin() as c:
        result=c.execute(text(sql),params)
        return [dict(x) for x in result.mappings()] if result.returns_rows else []
@router.get('/api/conversations')
def conversations(uid:int=Depends(user)):
    return query('SELECT id,title FROM conversations WHERE owner=:u ORDER BY id DESC',u=uid)
@router.post('/api/conversations')
def create(uid:int=Depends(user)):
    return query("INSERT INTO conversations(owner,title) VALUES(:u,'New chat') RETURNING id,title",u=uid)[0]
@router.get('/api/history')
def history(conversation_id:int|None=None,uid:int=Depends(user)):
    return query('SELECT id,question,answer,sources,provider,created,model_name,duration_ms,usage FROM messages WHERE owner=:u AND (CAST(:cid AS bigint) IS NULL OR conversation_id=:cid) ORDER BY id DESC LIMIT 100',u=uid,cid=conversation_id)
@router.get('/api/providers')
def providers(uid:int=Depends(user)):
    return DEFAULTS
@router.get('/api/documents/{did}/preview')
def preview(did:int,uid:int=Depends(user)):
    return query('SELECT k.page,k.content FROM chunks k JOIN documents d ON d.id=k.document_id WHERE d.owner=:u AND d.id=:d ORDER BY k.id LIMIT 200',u=uid,d=did)
@router.post('/api/chat/stream')
def chat(q:Chat,uid:int=Depends(user)):
    if q.provider not in DEFAULTS: raise HTTPException(400,'Unknown provider')
    cid=q.conversation_id
    if cid is not None and not query('SELECT id FROM conversations WHERE id=:c AND owner=:u',c=cid,u=uid): raise HTTPException(404,'Conversation not found')
    if cid is None: cid=create(uid)['id']
    chosen=q.model_name or DEFAULTS[q.provider]
    def events():
        def event(kind,value): return json.dumps({'type':kind,'data':value})+'\n'
        started=time.monotonic(); answer=''; usage={}
        try:
            v=json.dumps(model().encode(q.question,normalize_embeddings=True).tolist())
            sources=query('SELECT d.name,d.id AS document_id,k.page,k.content,1-(k.embedding <=> CAST(:v AS vector)) AS similarity FROM chunks k JOIN documents d ON d.id=k.document_id WHERE d.owner=:u AND (CAST(:did AS bigint) IS NULL OR d.id=:did) ORDER BY k.embedding <=> CAST(:v AS vector) LIMIT 5',v=v,u=uid,did=q.document_id)
            sources=[x for x in sources if x['similarity']>=0.25]
            yield event('sources',sources)
            if sources:
                for kind,value in stream(q.provider,chosen,prompt(q.question,sources)):
                    if kind=='token': answer+=value; yield event(kind,value)
                    else: usage=value
            else: answer='No sufficiently relevant evidence found.'; yield event('token',answer)
            duration=int((time.monotonic()-started)*1000)
            with engine().begin() as c:
                c.execute(text('INSERT INTO messages(owner,question,answer,sources,provider,conversation_id,model_name,duration_ms,usage) VALUES(:u,:q,:a,CAST(:s AS jsonb),:p,:c,:m,:d,CAST(:t AS jsonb))'),dict(u=uid,q=q.question,a=answer,s=json.dumps(sources),p=q.provider,c=cid,m=chosen,d=duration,t=json.dumps(usage)))
                c.execute(text("UPDATE conversations SET title=:t WHERE id=:c AND owner=:u AND title='New chat'"),dict(t=q.question[:80],c=cid,u=uid))
            yield event('done',{'conversation_id':cid,'duration_ms':duration,'usage':usage})
        except httpx.HTTPStatusError as e: yield event('error','Provider HTTP '+str(e.response.status_code))
        except Exception: yield event('error','Request failed. Check provider configuration and backend logs.')
    return StreamingResponse(events(),media_type='application/x-ndjson',headers={'X-Accel-Buffering':'no','Cache-Control':'no-cache'})
