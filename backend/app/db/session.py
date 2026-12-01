import os
from sqlalchemy import create_engine, text
from functools import lru_cache
@lru_cache
def engine():
    return create_engine(os.environ['DATABASE_URL'].replace('postgresql://','postgresql+psycopg://',1), pool_pre_ping=True)
