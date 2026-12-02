from app.ai.observability import enabled,report
from app.ai.retrieval.cross_encoder import rerank
from datetime import datetime,timezone

def test_trace_opt_in(monkeypatch):
    monkeypatch.setenv('DOCUMIND_TRACE_ENABLED','true');monkeypatch.setenv('LANGSMITH_API_KEY','test')
    assert enabled(True) and not enabled(False)
    monkeypatch.delenv('LANGSMITH_API_KEY');assert not enabled(True)

def test_trace_disabled(monkeypatch):
    monkeypatch.setenv('DOCUMIND_TRACE_ENABLED','false')
    assert report(True,datetime.now(timezone.utc),'gemini','rag','advanced',10,{},'success') is None

def test_cross_disabled(monkeypatch):
    monkeypatch.setenv('DOCUMIND_CROSS_ENCODER_ENABLED','false')
    assert rerank('q',[{'content':'a'}],1,True)[1]=='hybrid'

def test_cross_order(monkeypatch):
    import app.ai.retrieval.cross_encoder as module
    class Fake:
        def predict(self,*args,**kwargs): return [0.1,0.9]
    monkeypatch.setenv('DOCUMIND_CROSS_ENCODER_ENABLED','true');monkeypatch.setattr(module,'encoder',lambda:Fake())
    rows,method=rerank('q',[{'content':'a'},{'content':'b'}],1,True)
    assert rows[0]['content']=='b' and method=='cross-encoder'

def test_cross_fallback(monkeypatch):
    import app.ai.retrieval.cross_encoder as module
    def fail(): raise RuntimeError('offline')
    monkeypatch.setenv('DOCUMIND_CROSS_ENCODER_ENABLED','true');monkeypatch.setattr(module,'encoder',fail)
    assert 'unavailable' in rerank('q',[{'content':'a'}],1,True)[1]
