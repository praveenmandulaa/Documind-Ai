import pytest
from app.ai import agent

def test_valid_decision():
    assert agent.parse('{"tool":"count_documents","arguments":{}}')==('count_documents',{})
@pytest.mark.parametrize('raw',['{"tool":"delete_documents"}','{"tool":"count_documents","arguments":{"uid":2}}','{"tool":"get_document_metadata","arguments":{"document_id":"1"}}'])
def test_invalid_decision(raw):
    with pytest.raises(ValueError): agent.parse(raw)
def test_scope():
    assert agent.scoped('search_documents',{'question':'test'},2)['document_id']==2
    with pytest.raises(ValueError): agent.scoped('get_document_metadata',{'document_id':3},2)
def test_agent_calls(monkeypatch):
    decisions=iter([('count_documents',{}),('finish',{})])
    monkeypatch.setattr(agent,'decide',lambda *a:next(decisions))
    async def request(uid,name,args):
        assert uid==7
        return {'result':{'count':2}}
    monkeypatch.setattr(agent,'request',request)
    result=agent.run_agent({'uid':7,'provider':'gemini','question':'count'})
    assert result['agent_evidence'] and result['metrics']['agent_trace'][0]['status']=='ok'
