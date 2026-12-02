"""Deterministic reference-based metrics, not LLM-judged RAGAS scores."""
import re

def evaluate(answer,sources,expected_ids,reference):
    actual=[s.get('chunk_id') for s in sources if s.get('chunk_id') is not None]
    expected=set(expected_ids); found=set(actual)&expected
    cited=[int(x) for x in re.findall(r'\[(\d+)\]',answer)]
    a=set(re.findall(r'\w+',answer.lower())); b=set(re.findall(r'\w+',reference.lower()))
    return {'chunk_precision':len(found)/len(set(actual)) if actual and expected else None,
            'chunk_recall':len(found)/len(expected) if expected else None,
            'citation_index_validity':sum(1<=i<=len(sources) for i in cited)/len(cited) if cited else None,
            'reference_word_recall':len(a&b)/len(b) if b else None,
            'citation_count':len(cited),'retrieved_chunks':len(set(actual))}
