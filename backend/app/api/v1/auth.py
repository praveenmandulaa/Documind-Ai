from app.dependencies import *
from fastapi import APIRouter
router=APIRouter()
@router.post('/api/register')
def register(body:Credentials):
    try:
        with db() as c: c.execute('INSERT INTO users(email,password) VALUES(%s,%s)',(body.email.lower(),ph.hash(body.password)))
    except psycopg.errors.UniqueViolation: raise HTTPException(409,'Account already exists')
    return {'status':'created'}
@router.post('/api/login')
def login(body:Credentials):
    with db() as c: row=c.execute('SELECT * FROM users WHERE email=%s',(body.email.lower(),)).fetchone()
    try:
        if not row or not ph.verify(row['password'],body.password): raise ValueError()
    except Exception: raise HTTPException(401,'Invalid credentials')
    return {'token':jwt.encode({'sub':str(row['id']),'exp':datetime.now(timezone.utc)+timedelta(hours=2)},os.environ['JWT_SECRET'],algorithm='HS256')}
