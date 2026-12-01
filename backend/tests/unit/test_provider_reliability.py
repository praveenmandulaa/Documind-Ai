import httpx
import pytest
from app.services import providers as p

def unavailable():
    return httpx.HTTPStatusError('unavailable', request=httpx.Request('POST','https://example.com'), response=httpx.Response(503))

def test_gemini_retries(monkeypatch):
    calls=[]
    def fake(*args):
        calls.append(1)
        if len(calls)<3: raise unavailable()
        yield 'token','OK'
    monkeypatch.setattr(p,'_stream',fake)
    monkeypatch.setattr(p.time,'sleep',lambda _:None)
    assert list(p.stream('gemini','model','prompt'))==[('token','OK')]
    assert len(calls)==3

def test_no_retry_after_output(monkeypatch):
    calls=[]
    def fake(*args):
        calls.append(1)
        yield 'token','partial'
        raise unavailable()
    monkeypatch.setattr(p,'_stream',fake)
    with pytest.raises(p.ProviderError,match='503'):
        list(p.stream('gemini','model','prompt'))
    assert len(calls)==1
