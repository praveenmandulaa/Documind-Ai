from fastapi.testclient import TestClient
from app.main import create_app
def test_health_route():
    assert '/api/health' in create_app().openapi()['paths']
def test_stream_route():
    assert '/api/chat/stream' in create_app().openapi()['paths']
