"""Optional CPU reranker, loaded only on explicitly enabled requests."""
import os
from functools import lru_cache
from threading import Lock
lock=Lock()
@lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import CrossEncoder
    return CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2',device='cpu',max_length=512)

def rerank(question,rows,limit,requested):
    if not requested or os.getenv('DOCUMIND_CROSS_ENCODER_ENABLED')!='true':
        return rows[:limit],'hybrid'
    if not rows: return [],'hybrid'
    try:
        with lock:
            scores=encoder().predict([(question,r['content'][:2400]) for r in rows[:12]],batch_size=4,show_progress_bar=False)
        ranked=[dict(r,cross_encoder_score=float(score)) for r,score in zip(rows,scores)]
        return sorted(ranked,key=lambda r:-r['cross_encoder_score'])[:limit],'cross-encoder'
    except Exception:
        return rows[:limit],'hybrid (cross-encoder unavailable)'
