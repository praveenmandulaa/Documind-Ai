from fastapi import FastAPI
from app.api.v1 import auth, documents, chat
from app.db.session import engine, text
def create_app():
    app=FastAPI(title='DocuMind AI',version='2.0.0')
    for module in (auth,documents,chat): app.include_router(module.router)
    @app.get('/api/health')
    def health():
        with engine().connect() as c: c.execute(text('SELECT 1'))
        return {'status':'ok'}
    return app
app=create_app()
