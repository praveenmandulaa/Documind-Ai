import asyncio
import pytest
from app.main import create_app
from app.mcp_tools import server
from app.mcp_tools.client import request

def test_mcp_routes():
    paths=create_app().openapi()['paths']
    assert '/api/mcp/tools' in paths and '/api/mcp/invoke' in paths

def test_owner_scope(monkeypatch):
    monkeypatch.setenv('DOCUMIND_MCP_OWNER','7')
    def query(sql,**params):
        assert params['u']==7
        return []
    monkeypatch.setattr(server,'query',query)
    with pytest.raises(ValueError): server.get_document_metadata(99)

def test_real_stdio_discovery():
    result=asyncio.run(request(1))
    assert len(result['tools'])==8

def test_unknown_tool():
    with pytest.raises(ValueError): asyncio.run(request(1,'not_a_tool'))
