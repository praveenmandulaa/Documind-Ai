from datetime import datetime, timezone
from app.ai.observability import report
import json,time, httpx, logging, asyncio, threading, queue
from app.ai.control import Control, use_control, ExecutionStopped
from contextlib import closing
from app.services.providers import ProviderError
from typing import Literal
from app.ai.workflow import workflow, provider_chain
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
    mode:Literal["auto","rag","summary","comparison","tool","agent","multimodal"]="auto"
    retrieval_strategy:Literal["standard","advanced"]="standard"
    visual_consent:bool=False
    trace_consent:bool=False
    cross_encoder:bool=False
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
    return query('SELECT id,question,answer,sources,provider,created,model_name,duration_ms,usage,workflow FROM messages WHERE owner=:u AND (CAST(:cid AS bigint) IS NULL OR conversation_id=:cid) ORDER BY id DESC LIMIT 100',u=uid,cid=conversation_id)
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
    from app.ai.multimodal import visual_intent
    control=Control(180) if q.mode in ("agent","multimodal") or (q.mode=="auto" and visual_intent(q.question)) else None
    def events(emit):
        def event(kind,value): return json.dumps({'type':kind,'data':value})+'\n'
        started=time.monotonic(); wall_started=datetime.now(timezone.utc); answer=''; usage={}; status='error'
        try:
            state=workflow.invoke(dict(question=q.question,uid=uid,did=q.document_id,cid=cid,mode=q.mode,provider=q.provider,model_name=chosen,emit=emit,visual_consent=q.visual_consent,retrieval_strategy=q.retrieval_strategy,cross_encoder=q.cross_encoder))
            sources=state['sources']; metrics=state['metrics']; metrics.setdefault('retrieval_strategy',q.retrieval_strategy if metrics.get('mode')=='rag' else 'unknown'); metrics['retrieval_ms']=int((time.monotonic()-started)*1000)
            if control: control.remaining()
            generation_started=time.monotonic()
            emit({"phase":"generation","status":"running"})
            yield event('sources',sources)
            yield event('workflow',metrics)
            if 'direct' in state:
                answer=state['direct']; yield event('token',answer)
            elif sources or state.get("agent_evidence"):
                with closing(provider_chain(q.provider,chosen).stream(state['prompt'])) as upstream:
                    for kind,value in upstream:
                        if kind=='token': answer+=value; yield event(kind,value)
                        else: usage=value
            else: answer='No sufficiently relevant evidence found.'; yield event('token',answer)
            metrics['generation_ms']=int((time.monotonic()-generation_started)*1000)
            duration=int((time.monotonic()-started)*1000)
            if control: control.remaining()
            with engine().begin() as c:
                message_id=c.execute(text('INSERT INTO messages(owner,question,answer,sources,provider,conversation_id,model_name,duration_ms,usage,workflow) VALUES(:u,:q,:a,CAST(:s AS jsonb),:p,:c,:m,:d,CAST(:t AS jsonb),CAST(:w AS jsonb)) RETURNING id'),dict(u=uid,q=q.question,a=answer,s=json.dumps(sources),p=q.provider,c=cid,m=chosen,d=duration,t=json.dumps(usage),w=json.dumps(metrics))).scalar_one()
                c.execute(text("UPDATE conversations SET title=:t WHERE id=:c AND owner=:u AND title='New chat'"),dict(t=q.question[:80],c=cid,u=uid))
            status='success'
            yield event('done',{'id':message_id,'conversation_id':cid,'duration_ms':duration,'usage':usage,'workflow':metrics})
        except ExecutionStopped as e: yield event("error",str(e))
        except ProviderError as e: yield event('error',str(e))
        except httpx.HTTPStatusError as e: yield event('error','Provider HTTP '+str(e.response.status_code))
        except Exception: logging.getLogger(__name__).exception('Chat failed'); yield event('error','Request failed. Check provider configuration and backend logs.')
        finally:
            report(q.trace_consent,wall_started,q.provider,q.mode,q.retrieval_strategy,int((time.monotonic()-started)*1000),usage,status)
    async def live():
        if control is None:
            from starlette.concurrency import iterate_in_threadpool
            async for item in iterate_in_threadpool(events(lambda _:None)):
                yield item
            return
        output=queue.Queue(maxsize=64)
        def put(item):
            while not control.cancelled.is_set():
                try: output.put(item,timeout=.2); return
                except queue.Full: pass
        def emit(data): put(json.dumps({'type':'progress','data':data})+'\n')
        def worker():
            try:
                with use_control(control):
                    for item in events(emit):
                        if control.cancelled.is_set(): break
                        put(item)
            finally: put(None)
        thread=threading.Thread(target=worker,daemon=True)
        thread.start()
        try:
            while True:
                try: control.remaining()
                except ExecutionStopped as exc:
                    yield json.dumps({'type':'error','data':str(exc)})+'\n'; break
                try: item=await asyncio.to_thread(output.get,True,.25)
                except queue.Empty: continue
                if item is None: break
                yield item
        finally: control.cancelled.set()
    return StreamingResponse(live(),media_type='application/x-ndjson',headers={'X-Accel-Buffering':'no','Cache-Control':'no-cache'})

from pydantic import BaseModel
class Rename(BaseModel):
    title:str=Field(min_length=1,max_length=120)
@router.patch('/api/conversations/{cid}')
def rename(cid:int,body:Rename,uid:int=Depends(user)):
    rows=query('UPDATE conversations SET title=:t WHERE id=:c AND owner=:u RETURNING id,title',t=body.title,c=cid,u=uid)
    if not rows: raise HTTPException(404,'Conversation not found')
    return rows[0]
@router.delete('/api/conversations')
def remove_all(uid:int=Depends(user)):
    with engine().begin() as c:
        messages=c.execute(text('DELETE FROM messages WHERE owner=:u'),dict(u=uid)).rowcount
        conversations=c.execute(text('DELETE FROM conversations WHERE owner=:u'),dict(u=uid)).rowcount
    return {'status':'deleted','messages':messages,'conversations':conversations}

@router.delete('/api/conversations/{cid}')
def remove(cid:int,uid:int=Depends(user)):
    with engine().begin() as c:
        if not c.execute(text('SELECT id FROM conversations WHERE id=:c AND owner=:u FOR UPDATE'),dict(c=cid,u=uid)).first(): raise HTTPException(404,'Conversation not found')
        c.execute(text('DELETE FROM messages WHERE conversation_id=:c AND owner=:u'),dict(c=cid,u=uid))
        c.execute(text('DELETE FROM conversations WHERE id=:c AND owner=:u'),dict(c=cid,u=uid))
    return {'status':'deleted'}
class ProviderTest(BaseModel):
    provider:Literal['ollama','gemini','openai']
    model_name:str=Field(min_length=1,max_length=150)
@router.post('/api/providers/test')
def test_provider(body:ProviderTest,uid:int=Depends(user)):
    try:
        with closing(stream(body.provider,body.model_name,'Reply with OK only.')) as upstream:
            for kind,value in upstream:
                if kind=='token' and value: return {'status':'ok'}
    except ProviderError as e: raise HTTPException(502,str(e))
    except httpx.HTTPStatusError as e: raise HTTPException(502,f'Provider HTTP {e.response.status_code}')
    except Exception: raise HTTPException(502,'Provider connection failed')
    raise HTTPException(502,'Provider returned no text')
