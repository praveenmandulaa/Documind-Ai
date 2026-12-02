import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.production import RateLimiter, ProtectionMiddleware, validate_production


def test_rate_limit():
    limiter = RateLimiter(window=60)
    assert limiter.allow('a', 1, 0)
    assert not limiter.allow('a', 1, 1)
    assert limiter.allow('b', 1, 1)
    assert limiter.allow('a', 1, 60)


def test_bounded_buckets():
    limiter = RateLimiter(capacity=2)
    for i in range(5):
        assert limiter.allow(i, 1, i)
    assert len(limiter.buckets) == 2


def test_headers_and_rate_limit():
    app = FastAPI()
    app.add_middleware(ProtectionMiddleware)
    @app.post('/api/login')
    def login():
        return {'ok': True}
    client = TestClient(app)
    first = client.post('/api/login')
    assert first.headers['x-request-id']
    assert first.headers['cache-control'] == 'no-store'
    for _ in range(19):
        assert client.post('/api/login').status_code == 200
    assert client.post('/api/login').status_code == 429


def test_production_requires_secrets(monkeypatch):
    monkeypatch.setenv('DOCUMIND_ENV', 'production')
    monkeypatch.setenv('JWT_SECRET', 'short')
    with pytest.raises(RuntimeError):
        validate_production()
    monkeypatch.setenv('JWT_SECRET', 'a'*40)
    monkeypatch.setenv('DB_PASSWORD', 'localdev')
    with pytest.raises(RuntimeError):
        validate_production()
    monkeypatch.setenv('DB_PASSWORD', 'non-default-password')
    validate_production()
