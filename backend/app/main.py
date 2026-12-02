from fastapi import FastAPI, HTTPException
from app.production import ProtectionMiddleware, validate_production
import os
from app.api.v1 import auth, documents, chat, analysis, mcp, vision, evaluation
from app.db.session import engine, text
def create_app():
    validate_production()
    production = os.getenv('DOCUMIND_ENV') == 'production'
    app=FastAPI(title='DocuMind AI',version='4.5.0', docs_url=None if production else '/docs', redoc_url=None if production else '/redoc', openapi_url=None if production else '/openapi.json')
    app.add_middleware(ProtectionMiddleware)
    for module in (auth,documents,chat,analysis,mcp,vision,evaluation): app.include_router(module.router)
    @app.get('/api/health')
    def health():
        with engine().connect() as c: c.execute(text('SELECT 1'))
        return {'status':'ok'}
    @app.get('/api/live')
    def live():
        return {'status':'ok'}
    @app.get('/api/ready')
    def ready():
        try:
            with engine().connect() as c: c.execute(text('SELECT 1'))
        except Exception:
            raise HTTPException(503, 'Database unavailable')
        return {'status':'ready'}
    return app
app=create_app()
