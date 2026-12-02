import pytest
from contextlib import asynccontextmanager
from app.ai.control import Control, Cancelled, DeadlineExceeded, use_control, remaining
from app.ai import agent

def test_deadline():
    with use_control(Control(0)):
        with pytest.raises(DeadlineExceeded): remaining()

def test_cancel():
    c=Control(); c.cancelled.set()
    with use_control(c):
        with pytest.raises(Cancelled): remaining()

def test_inventory_without_llm(monkeypatch):
    class Tools:
        async def call(self,name,args):
            assert name=='count_documents'; return {'result':{'count':3}}
    @asynccontextmanager
    async def session(uid):
        assert uid==7; yield Tools()
    monkeypatch.setattr(agent,'open_tools',session)
    monkeypatch.setattr(agent,'decide',lambda *a:pytest.fail('LLM called'))
    progress=[]
    result=agent.run_agent(dict(uid=7,provider='gemini',question='How many documents have I uploaded?',emit=progress.append))
    assert '3 uploaded' in result['direct'] and progress[-1]['status']=='ok'

def test_session_reuse_and_duplicate(monkeypatch):
    calls=[]; sessions=[]
    class Tools:
        async def call(self,name,args):
            calls.append(name); return {'result':{'count':2}}
    @asynccontextmanager
    async def session(uid):
        sessions.append(uid); yield Tools()
    monkeypatch.setattr(agent,'open_tools',session)
    decisions=iter([('count_documents',{}),('get_document_statistics',{}),('count_documents',{})])
    monkeypatch.setattr(agent,'decide',lambda *a:next(decisions))
    result=agent.run_agent(dict(uid=7,provider='gemini',question='inspect inventory'))
    assert sessions==[7] and calls==['count_documents','get_document_statistics']
    assert result['agent_evidence']
