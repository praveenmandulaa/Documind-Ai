from app.dependencies import *
from fastapi import APIRouter
from app.services.ocr import extract_with_ocr
router=APIRouter()
@router.post('/api/documents')
def upload(file:UploadFile=File(...),uid:int=Depends(user)):
    data=file.file.read(10*1024*1024+1)
    if len(data)>10*1024*1024: raise HTTPException(413,'10 MB limit')
    name=(file.filename or 'document')[:255]
    try:
        extracted,ocr_pages=extract_with_ocr(name,data)
        parts=[(page,t) for page,txt in extracted for t in chunks(txt)]
    except ValueError as exc: raise HTTPException(400,str(exc))
    except Exception: raise HTTPException(400,'Cannot parse document')
    if not parts or len(parts)>2000: raise HTTPException(400,'No text or too many chunks')
    vectors=model().encode([t for _,t in parts],normalize_embeddings=True).tolist()
    try:
        with db() as c:
            did=c.execute('INSERT INTO documents(owner,name,hash) VALUES(%s,%s,%s) RETURNING id',(uid,name,hashlib.sha256(data).hexdigest())).fetchone()['id']
            for (page,t),v in zip(parts,vectors): c.execute('INSERT INTO chunks(document_id,page,content,embedding) VALUES(%s,%s,%s,%s::vector)',(did,page,t,json.dumps(v)))
    except psycopg.errors.UniqueViolation: raise HTTPException(409,'Duplicate document')
    return {'id':did,'chunks':len(parts),'ocr_pages':ocr_pages}
@router.get('/api/documents')
def documents(uid:int=Depends(user)):
    with db() as c: return c.execute('SELECT id,name FROM documents WHERE owner=%s ORDER BY id DESC',(uid,)).fetchall()
@router.delete('/api/documents/{did}')
def delete(did:int,uid:int=Depends(user)):
    with db() as c:
        if not c.execute('DELETE FROM documents WHERE id=%s AND owner=%s',(did,uid)).rowcount: raise HTTPException(404,'Not found')
    return {'status':'deleted'}
