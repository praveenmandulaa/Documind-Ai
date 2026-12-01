from app.main import create_app
from app.services.ocr import extract_with_ocr
from app.api.v1.analysis import DocumentAnalysis

def test_analysis_route():
    assert '/api/documents/{did}/analysis' in create_app().openapi()['paths']

def test_text_no_ocr():
    assert extract_with_ocr('test.txt',b'hello') == ([(None,'hello')],[])

def test_structured_analysis():
    result=DocumentAnalysis(document_id=1,name='a',chunks=1,indexed_pages=0,indexed_words=2,sample='a b',note='test')
    assert result.model_dump()['chunks']==1
