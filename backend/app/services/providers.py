import os, json, httpx
from urllib.parse import quote
DEFAULTS={'ollama':os.getenv('OLLAMA_MODEL','qwen2.5:0.5b'),'gemini':os.getenv('GEMINI_MODEL','gemini-3.1-flash-lite'),'openai':os.getenv('OPENAI_MODEL','gpt-4o-mini')}
def stream(provider, model, prompt):
    headers={}; usage={}
    if provider == 'ollama':
        url = os.environ['OLLAMA_URL'] + '/api/generate'

        body = {
            'model': model,
            'prompt': prompt,
            'stream': True,
            'keep_alive': '30m',
            'options': {
                'num_predict': 256,
                'num_ctx': 4096,
                'temperature': 0.2,
                'repeat_penalty': 1.15
            }
        }
    elif provider=='openai':
        url='https://api.openai.com/v1/chat/completions'; headers={'Authorization':'Bearer '+os.environ['OPENAI_API_KEY']}; body={'model':model,'messages':[{'role':'user','content':prompt}],'stream':True,'stream_options':{'include_usage':True}}
    elif provider=='gemini':
        url='https://generativelanguage.googleapis.com/v1beta/models/'+quote(model,safe='')+':streamGenerateContent?alt=sse'; headers={'x-goog-api-key':os.environ['GEMINI_API_KEY']}; body={'contents':[{'parts':[{'text':prompt}]}]}
    else: raise ValueError('Unknown provider')
    with httpx.Client(timeout=180) as h, h.stream('POST',url,json=body,headers=headers) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if provider!='ollama':
                if not line.startswith('data:'): continue
                line=line[5:].strip()
            if not line or line=='[DONE]': continue
            d=json.loads(line)
            if d.get('error'): raise ValueError('Provider error')
            if provider=='ollama':
                token=d.get('response',''); usage={'input':d.get('prompt_eval_count'),'output':d.get('eval_count')} if d.get('done') else usage
            elif provider=='openai':
                token=(d.get('choices') or [{}])[0].get('delta',{}).get('content') or ''
                if d.get('usage'): usage={'input':d['usage'].get('prompt_tokens'),'output':d['usage'].get('completion_tokens')}
            else:
                token=''.join(x.get('text','') for c in d.get('candidates',[]) for x in c.get('content',{}).get('parts',[]) if not x.get('thought'))
                if d.get('usageMetadata'): usage={'input':d['usageMetadata'].get('promptTokenCount'),'output':d['usageMetadata'].get('candidatesTokenCount')}
            if token: yield ('token',token)
    yield ('usage',usage)
