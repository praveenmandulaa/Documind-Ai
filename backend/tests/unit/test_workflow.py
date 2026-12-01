from app.ai.workflow import fuse, route

def test_fusion():
    a={'chunk_id':1}; b={'chunk_id':2}; c={'chunk_id':3}
    assert fuse([a,b],[c,b])[0]['chunk_id']==2

def test_route(monkeypatch):
    monkeypatch.setattr('app.ai.workflow.query',lambda *a,**k:[])
    assert route(dict(question='How many documents have I uploaded?',uid=1,cid=1))['mode']=='tool'
    assert route(dict(question='Compare these documents',uid=1,cid=1))['mode']=='comparison'
