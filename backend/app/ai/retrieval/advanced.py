"""Bounded local query expansion, rank fusion and semantic reranking."""
import re, time, json, math
from app.ai.control import remaining

STOP=set('a an the is are was were be to of in on for and or what which how please tell me about does do did can you it this that its'.split())
def terms(text):
    return [w for w in re.findall(r'\b\w+\b',text.lower()) if w not in STOP]

def variants(question,history):
    q=' '.join(question.split())[:4000]
    previous=history[-1]['question'][:600] if history else ''
    rewritten=(previous+' '+q) if previous and re.search(r'\b(it|its|that|those|them|this|they)\b',q,re.I) else q
    compact=' '.join(dict.fromkeys(terms(rewritten)))[:1000]
    return list(dict.fromkeys(x for x in (q,rewritten,compact) if x))[:3]

def rank(groups,question,limit):
    rows={}; scores={}; semantic={}
    for group in groups:
        seen=set()
        for i,r in enumerate(group,1):
            k=r['chunk_id']
            if k in seen: continue
            seen.add(k); rows[k]=r; scores[k]=scores.get(k,0)+1/(60+i)
            semantic[k]=max(semantic.get(k,0),max(0,float(r.get('similarity') or 0)))
    peak=max(scores.values(),default=1); wanted=set(terms(question))
    def score(k):
        overlap=len(wanted.intersection(terms(rows[k]['content'])))/max(1,len(wanted))
        return .45*scores[k]/peak+.40*semantic[k]+.15*overlap
    return [dict(rows[k],rank_score=round(score(k),6)) for k in sorted(rows,key=lambda k:(-score(k),k))[:limit]]

def retrieve_advanced(s,query,model,base,fields,limit):
    start=time.monotonic(); qs=variants(s['question'],s.get('history',[])); groups=[]; nv=nk=0
    p={'u':s['uid'],'did':s.get('did')}
    for q in qs:
        remaining(); v=json.dumps(model().encode(q,normalize_embeddings=True).tolist())
        vector=query(fields+',1-(k.embedding <=> CAST(:v AS vector)) AS similarity'+base+'AND k.embedding IS NOT NULL ORDER BY k.embedding <=> CAST(:v AS vector) LIMIT 20',v=v,**p)
        vector=[r for r in vector if r['similarity']>=.25]
        keyword=query(fields+",ts_rank_cd(to_tsvector('english',coalesce(k.content,'')),websearch_to_tsquery('english',:q)) AS keyword_score"+base+"AND to_tsvector('english',coalesce(k.content,'')) @@ websearch_to_tsquery('english',:q) ORDER BY keyword_score DESC LIMIT 20",q=q,**p)
        groups.extend((vector,keyword)); nv+=len(vector); nk+=len(keyword)
    from app.ai.retrieval.cross_encoder import rerank
    rows,reranker=rerank(s['question'],rank(groups,' '.join(qs),12),limit,s.get('cross_encoder',False))
    # Same-page neighboring chunks approximate parent context without reindexing.
    for r in rows:
        remaining()
        neighbors=query(fields+base+'AND d.id=:parent AND k.page IS NOT DISTINCT FROM :page AND k.id<>:anchor ORDER BY abs(k.id-:anchor),k.id LIMIT 2',parent=r['document_id'],page=r['page'],anchor=r['chunk_id'],**p)
        r['anchor_content']=r['content']; r['neighbor_chunk_ids']=[n['chunk_id'] for n in neighbors]
        r['content']=r['content'][:1800]+''.join('\n[Nearby context] '+n['content'][:400] for n in neighbors)
    return {'sources':rows,'metrics':{'mode':s['mode'],'retrieval_strategy':'advanced','query_count':len(qs),'vector':nv,'keyword':nk,'retrieved':len(rows),'reranker':reranker,'parent_context':'same-page neighbors','retrieval_stage_ms':int((time.monotonic()-start)*1000)}}
