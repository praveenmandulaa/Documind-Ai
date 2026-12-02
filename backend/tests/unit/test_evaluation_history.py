import pytest
from fastapi import HTTPException
from app.api.v1.evaluation import message,ImportScores,import_scores

def test_message_scope():
    class DB:
        def execute(self,sql,args):
            assert 'owner=%s' in sql and args==(4,7)
            return self
        def fetchone(self): return None
    with pytest.raises(HTTPException) as e: message(DB(),7,4)
    assert e.value.status_code==404

def test_invalid_import():
    with pytest.raises(HTTPException) as e: import_scores(ImportScores(message_id=1,metrics={'faithfulness':1.5}),1)
    assert e.value.status_code==400

def test_evaluation_history_routes():
    from app.main import create_app
    paths=create_app().openapi()['paths']
    assert 'get' in paths['/api/evaluation'] and '/api/evaluation/{mid}/dataset' in paths
