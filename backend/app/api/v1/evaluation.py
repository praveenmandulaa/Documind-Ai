from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from psycopg.types.json import Jsonb
from app.dependencies import user, db
from app.ai.evaluation.metrics import evaluate
router=APIRouter()
class Evaluation(BaseModel):
    message_id:int
    expected_chunk_ids:list[int]=Field(default_factory=list,max_length=100)
    reference:str=Field(default='',max_length=8000)
class ImportScores(BaseModel):
    message_id:int
    metrics:dict[str,float|None]

def message(c,uid,mid):
    row=c.execute('SELECT id,question,answer,sources,workflow,duration_ms,usage FROM messages WHERE id=%s AND owner=%s',(mid,uid)).fetchone()
    if not row: raise HTTPException(404,'Message not found')
    return row

def save(c,uid,row,method,metrics):
    return c.execute('INSERT INTO evaluation_runs(owner,message_id,method,metrics,strategy,duration_ms,usage) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id,created',(uid,row['id'],method,Jsonb(metrics),(row['workflow'] or {}).get('retrieval_strategy','unknown'),row['duration_ms'],Jsonb(row['usage'] or {}))).fetchone()
@router.post('/api/evaluation')
def score(body:Evaluation,uid:int=Depends(user)):
    with db() as c:
        row=message(c,uid,body.message_id)
        metrics=evaluate(row['answer'],row['sources'] or [],body.expected_chunk_ids,body.reference)
        saved=save(c,uid,row,'deterministic',metrics)
    return {'message_id':body.message_id,'metrics':metrics,'method':'deterministic reference metrics; not RAGAS',**saved}
@router.get('/api/evaluation')
def history(uid:int=Depends(user)):
    with db() as c:
        return c.execute('SELECT id,message_id,method,metrics,strategy,duration_ms,usage,created FROM evaluation_runs WHERE owner=%s ORDER BY id DESC LIMIT 100',(uid,)).fetchall()
@router.get('/api/evaluation/{mid}/dataset')
def dataset(mid:int,uid:int=Depends(user)):
    with db() as c: row=message(c,uid,mid)
    return {'message_id':mid,'user_input':row['question'],'response':row['answer'],'retrieved_contexts':[s['content'] for s in row['sources'] or [] if s.get('content')],'reference':''}
@router.post('/api/evaluation/import')
def import_scores(body:ImportScores,uid:int=Depends(user)):
    allowed={'faithfulness','answer_relevancy','context_precision','context_recall'}
    if not body.metrics or not set(body.metrics)<=allowed or any(v is not None and not 0<=v<=1 for v in body.metrics.values()):
        raise HTTPException(400,'Invalid RAGAS scores')
    with db() as c:
        row=message(c,uid,body.message_id)
        return save(c,uid,row,'ragas-imported (client supplied)',body.metrics)
@router.delete('/api/evaluation/{eid}')
def delete(eid:int,uid:int=Depends(user)):
    with db() as c:
        if not c.execute('DELETE FROM evaluation_runs WHERE id=%s AND owner=%s RETURNING id',(eid,uid)).fetchone(): raise HTTPException(404,'Evaluation not found')
    return {'status':'deleted'}
