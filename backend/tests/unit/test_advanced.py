from app.ai.retrieval.advanced import variants,rank,retrieve_advanced
from app.ai.evaluation.metrics import evaluate

def test_query_variants():
    result=variants('What are its features?', [{'question':'Explain PostgreSQL'}])
    assert result[0]=='What are its features?'
    assert 'PostgreSQL' in result[1] and len(result)<=3

def test_rank():
    a={'chunk_id':1,'content':'unrelated','similarity':.3}; b={'chunk_id':2,'content':'PostgreSQL database','similarity':.9}
    assert rank([[a,b],[b]],'PostgreSQL database',1)[0]['chunk_id']==2

def test_scope_and_neighbors():
    class Vector:
        def tolist(self): return [0.1]
    class Model:
        def encode(self,*a,**k): return Vector()
    def query(sql,**p):
        assert p['u']==7 and p['did']==2
        if 'anchor' in p:
            assert p['parent']==2 and p['page']==1
            return [{'chunk_id':4,'content':'neighbor'}]
        return [{'chunk_id':3,'document_id':2,'name':'a.pdf','page':1,'content':'database','similarity':.8}]
    result=retrieve_advanced({'uid':7,'did':2,'question':'database','mode':'rag'},query,Model,' BASE ',' FIELDS ',4)
    assert result['sources'][0]['neighbor_chunk_ids']==[4]
    assert result['metrics']['query_count']==1

def test_metrics():
    m=evaluate('Database [1] [3]',[{'chunk_id':1},{'chunk_id':2}],[1,3],'Database')
    assert m['chunk_precision']==.5 and m['chunk_recall']==.5 and m['citation_index_validity']==.5

def test_empty_metrics():
    assert evaluate('',[],[],'')['chunk_precision'] is None

def test_evaluation_route():
    from app.main import create_app
    assert '/api/evaluation' in create_app().openapi()['paths']
