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
@lru_cache(maxsize=1)
def model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2',device='cpu')
