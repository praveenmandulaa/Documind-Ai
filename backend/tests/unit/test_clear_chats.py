from unittest.mock import MagicMock
from app.api.v1 import chat
from app.main import create_app

def test_clear_route():
    assert 'delete' in create_app().openapi()['paths']['/api/conversations']

def test_clear_owner_scope(monkeypatch):
    engine=MagicMock(); conn=engine.begin.return_value.__enter__.return_value
    conn.execute.return_value.rowcount=2
    monkeypatch.setattr(chat,'engine',lambda:engine)
    assert chat.remove_all(42)=={'status':'deleted','messages':2,'conversations':2}
    calls=conn.execute.call_args_list
    assert len(calls)==2
    assert [str(c.args[0]) for c in calls]==['DELETE FROM messages WHERE owner=:u','DELETE FROM conversations WHERE owner=:u']
    assert all(c.args[1]=={'u':42} for c in calls)
