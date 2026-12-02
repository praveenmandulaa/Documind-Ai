import asyncio
from contextlib import asynccontextmanager
import pytest
from app.ai.multimodal import visual_intent,pages_for,execute_visual
from app.ai import workflow
from app.mcp_tools import client,server


def test_visual_intent():
    assert visual_intent('Explain the chart on page 2')
    assert not visual_intent('What are the candidate skills?')


def test_page_bounds():
    assert pages_for('Compare pages 2 and 3')==[2,3]
    assert pages_for('Explain image')==[1]
    with pytest.raises(ValueError): pages_for('pages 1 to 4')


def test_consent_before_tools(monkeypatch):
    def forbidden(*args,**kwargs): pytest.fail('No tool allowed')
    monkeypatch.setattr(client,'open_tools',forbidden)
    result=asyncio.run(execute_visual({'did':2,'question':'chart','uid':7},lambda _:None))
    assert 'permission' in result['direct']


def test_server_consent(monkeypatch):
    monkeypatch.setenv('DOCUMIND_VISUAL_CONSENT','0')
    with pytest.raises(ValueError,match='consent'): server.analyze_visual_page(1,1,'chart')


def test_fused_sources(monkeypatch):
    class Tools:
        async def call(self,name,args):
            assert name=='analyze_visual_page' and args['document_id']==2
            return {'result':{'source':{'document_id':2,'name':'chart.pdf','page':args['page']},'answer':'Visible chart','model':'gemini'}}
    @asynccontextmanager
    async def session(uid,visual_consent=False):
        assert uid==7 and visual_consent
        yield Tools()
    monkeypatch.setattr(client,'open_tools',session)
    monkeypatch.setattr(workflow,'retrieve',lambda s:{'sources':[{'name':'chart.pdf','page':1,'content':'Indexed text','document_id':2}]})
    result=asyncio.run(execute_visual({'did':2,'uid':7,'visual_consent':True,'question':'chart pages 1 and 2'},lambda _:None))
    assert result['metrics']['visual_pages']==2
    assert [r['evidence_type'] for r in result['sources']]==['visual','visual','text']
    assert '[3]' in result['prompt']


def test_visual_route(monkeypatch):
    monkeypatch.setattr(workflow,'query',lambda *a,**k:[])
    assert workflow.route({'question':'Explain chart','uid':7,'cid':1,'mode':'auto'})['mode']=='multimodal'
