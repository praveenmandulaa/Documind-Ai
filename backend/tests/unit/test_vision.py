import io
import pytest
from PIL import Image
from app.services import vision
from app.main import create_app

def test_render_image():
    b=io.BytesIO(); Image.new('RGB',(20,30)).save(b,format='PNG')
    assert vision.render('test.png',b.getvalue(),1).startswith(b'\xff\xd8')
    with pytest.raises(ValueError): vision.render('test.png',b.getvalue(),2)

def test_visual_routes():
    paths=create_app().openapi()['paths']
    assert '/api/documents/{did}/vision' in paths
    assert '/api/documents/{did}/original' in paths

def test_missing_original(monkeypatch):
    class DB:
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def execute(self,sql,args):
            assert args==(7,99)
            return self
        def fetchone(self): return None
    monkeypatch.setattr(vision,'db',DB)
    with pytest.raises(LookupError): vision.load(7,99)
