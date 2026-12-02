from fastapi import FastAPI
from app.api.v1 import auth, documents, chat, analysis, mcp, vision, evaluation
from app.db.session import engine, text
def create_app():
    app=FastAPI(title='DocuMind AI',version='4.4.2')
    for module in (auth,documents,chat,analysis,mcp,vision,evaluation): app.include_router(module.router)
    @app.get('/api/health')
    def health():
        with engine().connect() as c: c.execute(text('SELECT 1'))
        return {'status':'ok'}
    return app
app=create_app()
