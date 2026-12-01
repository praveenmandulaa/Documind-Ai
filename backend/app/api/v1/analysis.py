from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.dependencies import user, db
router=APIRouter()
class DocumentAnalysis(BaseModel):
    document_id:int
    name:str
    chunks:int
    indexed_pages:int
    indexed_words:int
    sample:str
    note:str
@router.get('/api/documents/{did}/analysis',response_model=DocumentAnalysis)
def analyze(did:int,uid:int=Depends(user)):
    with db() as c:
        doc=c.execute('SELECT id,name FROM documents WHERE id=%s AND owner=%s',(did,uid)).fetchone()
        if not doc: raise HTTPException(404,'Document not found')
        rows=c.execute('SELECT page,content FROM chunks WHERE document_id=%s ORDER BY id',(did,)).fetchall()
    return DocumentAnalysis(document_id=did,name=doc['name'],chunks=len(rows),indexed_pages=len({r['page'] for r in rows if r['page'] is not None}),indexed_words=sum(len(r['content'].split()) for r in rows),sample=' '.join(r['content'] for r in rows[:2])[:1000],note='Indexed word count includes overlapping chunks; not an original document word count.')
