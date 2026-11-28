import os, hashlib, json
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from contextlib import asynccontextmanager
import jwt, psycopg, httpx
from psycopg.rows import dict_row
from argon2 import PasswordHasher
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Header
from pydantic import BaseModel, Field
from core import extract, chunks, prompt

def db(): return psycopg.connect(os.environ['DATABASE_URL'], row_factory=dict_row)
ph=PasswordHasher()
@asynccontextmanager
async def lifespan(app):
    with db() as c:
        c.execute('CREATE EXTENSION IF NOT EXISTS vector')
        c.execute('''CREATE TABLE IF NOT EXISTS users(id bigserial PRIMARY KEY,email text UNIQUE NOT NULL,password text NOT NULL);
        CREATE TABLE IF NOT EXISTS documents(id bigserial PRIMARY KEY,owner bigint REFERENCES users(id),name text NOT NULL,hash text NOT NULL, UNIQUE(owner,hash));
        CREATE TABLE IF NOT EXISTS chunks(id bigserial PRIMARY KEY,document_id bigint REFERENCES documents(id) ON DELETE CASCADE,page int,content text,embedding vector(384));
        CREATE TABLE IF NOT EXISTS messages(id bigserial PRIMARY KEY,owner bigint REFERENCES users(id),question text,answer text,sources jsonb,provider text,created timestamptz DEFAULT now());''')
    yield
app=FastAPI(title='DocuMind AI',lifespan=lifespan)
class Credentials(BaseModel):
    email:str=Field(min_length=3,max_length=254)
    password:str=Field(min_length=8,max_length=128)
class Question(BaseModel):
    question:str=Field(min_length=1,max_length=4000)
    provider:str='ollama'
    document_id:int|None=None

def user(authorization:str=Header(default='')):
    try: return int(jwt.decode(authorization.removeprefix('Bearer '),os.environ['JWT_SECRET'],algorithms=['HS256'])['sub'])
    except Exception: raise HTTPException(401,'Invalid or expired token')
@app.get('/api/health')
def health(): return {'status':'ok'}
@app.post('/api/register')
def register(body:Credentials):
    try:
        with db() as c: c.execute('INSERT INTO users(email,password) VALUES(%s,%s)',(body.email.lower(),ph.hash(body.password)))
    except psycopg.errors.UniqueViolation: raise HTTPException(409,'Account already exists')
    return {'status':'created'}
@app.post('/api/login')
def login(body:Credentials):
    with db() as c: row=c.execute('SELECT * FROM users WHERE email=%s',(body.email.lower(),)).fetchone()
    try:
        if not row or not ph.verify(row['password'],body.password): raise ValueError()
    except Exception: raise HTTPException(401,'Invalid credentials')
    return {'token':jwt.encode({'sub':str(row['id']),'exp':datetime.now(timezone.utc)+timedelta(hours=2)},os.environ['JWT_SECRET'],algorithm='HS256')}
@lru_cache(maxsize=1)
def model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2',device='cpu')
@app.post('/api/documents')
def upload(file:UploadFile=File(...),uid:int=Depends(user)):
    data=file.file.read(10*1024*1024+1)
    if len(data)>10*1024*1024: raise HTTPException(413,'10 MB limit')
    name=(file.filename or 'document')[:255]
    try: parts=[(page,t) for page,txt in extract(name,data) for t in chunks(txt)]
    except Exception: raise HTTPException(400,'Cannot parse document')
    if not parts or len(parts)>2000: raise HTTPException(400,'No text or too many chunks')
    vectors=model().encode([t for _,t in parts],normalize_embeddings=True).tolist()
    try:
        with db() as c:
            did=c.execute('INSERT INTO documents(owner,name,hash) VALUES(%s,%s,%s) RETURNING id',(uid,name,hashlib.sha256(data).hexdigest())).fetchone()['id']
            for (page,t),v in zip(parts,vectors): c.execute('INSERT INTO chunks(document_id,page,content,embedding) VALUES(%s,%s,%s,%s::vector)',(did,page,t,json.dumps(v)))
    except psycopg.errors.UniqueViolation: raise HTTPException(409,'Duplicate document')
    return {'id':did,'chunks':len(parts)}
@app.get('/api/documents')
def documents(uid:int=Depends(user)):
    with db() as c: return c.execute('SELECT id,name FROM documents WHERE owner=%s ORDER BY id DESC',(uid,)).fetchall()
@app.delete('/api/documents/{did}')
def delete(did:int,uid:int=Depends(user)):
    with db() as c:
        if not c.execute('DELETE FROM documents WHERE id=%s AND owner=%s',(did,uid)).rowcount: raise HTTPException(404,'Not found')
    return {'status':'deleted'}
def generate(provider,p):
    with httpx.Client(timeout=180) as h:
        if provider=='ollama':
            r=h.post(os.environ['OLLAMA_URL']+'/api/generate',json={'model':os.environ['OLLAMA_MODEL'],'prompt':p,'stream':False}); r.raise_for_status(); return r.json()['response']
        if provider=='openai' and os.getenv('OPENAI_API_KEY'):
            r=h.post('https://api.openai.com/v1/chat/completions',headers={'Authorization':'Bearer '+os.environ['OPENAI_API_KEY']},json={'model':'gpt-4o-mini','messages':[{'role':'user','content':p}]}); r.raise_for_status(); return r.json()['choices'][0]['message']['content']
        if provider=='gemini' and os.getenv('GEMINI_API_KEY'):
            r=h.post('https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent',headers={'x-goog-api-key':os.environ['GEMINI_API_KEY']},json={'contents':[{'parts':[{'text':p}]}]}); r.raise_for_status(); return r.json()['candidates'][0]['content']['parts'][0]['text']
    raise ValueError('Provider not configured')
@app.post('/api/chat')
def chat(q:Question,uid:int=Depends(user)):
    v=json.dumps(model().encode(q.question,normalize_embeddings=True).tolist())
    with db() as c:
        rows=c.execute('SELECT d.name,d.id AS document_id,k.page,k.content,1-(k.embedding <=> %s::vector) AS similarity FROM chunks k JOIN documents d ON d.id=k.document_id WHERE d.owner=%s AND (%s::bigint IS NULL OR d.id=%s) ORDER BY k.embedding <=> %s::vector LIMIT 5',(v,uid,q.document_id,q.document_id,v)).fetchall()
    sources=[r for r in rows if r['similarity']>=0.25]
    if not sources: answer='No sufficiently relevant evidence found.'
    else:
        try: answer=generate(q.provider,prompt(q.question,sources))
        except Exception: raise HTTPException(502,'AI provider unavailable or not configured. Check model and credentials.')
    with db() as c: c.execute('INSERT INTO messages(owner,question,answer,sources,provider) VALUES(%s,%s,%s,%s::jsonb,%s)',(uid,q.question,answer,json.dumps(sources),q.provider))
    return {'answer':answer,'sources':sources}
@app.get('/api/history')
def history(uid:int=Depends(user)):
    with db() as c: return c.execute('SELECT question,answer,sources,provider,created FROM messages WHERE owner=%s ORDER BY id DESC LIMIT 50',(uid,)).fetchall()

