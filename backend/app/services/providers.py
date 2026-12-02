import os, json, httpx, time, random
from urllib.parse import quote
from app.ai.control import remaining, current
DEFAULTS={'ollama':os.getenv('OLLAMA_MODEL','qwen2.5:0.5b'),'gemini':os.getenv('GEMINI_MODEL','gemini-3.1-flash-lite'),'openai':os.getenv('OPENAI_MODEL','gpt-4o-mini')}
class ProviderError(Exception):
    pass

def error_message(status):
    return {503: 'Provider temporarily overloaded (HTTP 503). Try again later or select another provider.', 429: 'Provider quota or rate limit exceeded (HTTP 429). Check your account limits.', 401: 'Provider authentication failed (HTTP 401). Check credentials.', 403: 'Provider access denied (HTTP 403). Check permissions.', 404: 'Provider model not found (HTTP 404). Check the model name.'}.get(status, f'Provider request failed (HTTP {status}).')

def stream(provider, model, prompt):
    for attempt in range(4 if provider == 'gemini' else 1):
        emitted = False
        try:
            remaining()
            for kind, value in _stream(provider, model, prompt):
                remaining()
                if kind == 'token': emitted = True
                yield kind, value
            return
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if provider == 'gemini' and status in (500, 502, 503, 504) and not emitted and attempt < 3:
                delay = min(2 ** (attempt + 1) + random.uniform(0, .25), remaining())
                control = current.get()
                if control: control.cancelled.wait(delay)
                else: time.sleep(delay)
                remaining()
                continue
            raise ProviderError(error_message(status)) from None
        except httpx.TimeoutException as exc:
            if provider == "gemini" and not emitted and attempt < 1:
                remaining()
                continue
            raise ProviderError(f'Provider timed out: {type(exc).__name__}') from exc

def _stream(provider, model, prompt):
    headers={}; usage={}; finish_reason=None
    if provider=='ollama':
        url=os.environ['OLLAMA_URL']+'/api/generate'; body={'model':model,'prompt':prompt,'stream':True,'keep_alive':'30m','options':{'num_predict':256,'num_ctx':4096,'temperature':0.2,'repeat_penalty':1.15}}
    elif provider=='openai':
        url='https://api.openai.com/v1/chat/completions'; headers={'Authorization':'Bearer '+os.environ['OPENAI_API_KEY']}; body={'model':model,'messages':[{'role':'user','content':prompt}],'stream':True,'stream_options':{'include_usage':True}}
    elif provider=='gemini':
        url='https://generativelanguage.googleapis.com/v1beta/models/'+quote(model,safe='')+':streamGenerateContent?alt=sse'; headers={'x-goog-api-key':os.environ['GEMINI_API_KEY']}; body={'contents':[{'parts':[{'text':prompt}]}]}
    else: raise ValueError('Unknown provider')
    budget = remaining()
    read = min(30.0 if current.get() else 120.0, budget)
    with httpx.Client(timeout=httpx.Timeout(connect=min(20.0,budget), read=read, write=min(30.0,budget), pool=min(30.0,budget))) as h, h.stream('POST',url,json=body,headers=headers) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            remaining()
            if provider!='ollama':
                if not line.startswith('data:'): continue
                line=line[5:].strip()
            if not line or line=='[DONE]': continue
            d=json.loads(line)
            if d.get('error'): raise ValueError('Provider error')
            if provider=='ollama':
                if d.get('done'): finish_reason=d.get('done_reason')
                token=d.get('response',''); usage={'input':d.get('prompt_eval_count'),'output':d.get('eval_count')} if d.get('done') else usage
            elif provider=='openai':
                token=(d.get('choices') or [{}])[0].get('delta',{}).get('content') or ''
                finish_reason=(d.get('choices') or [{}])[0].get('finish_reason') or finish_reason
                if d.get('usage'): usage={'input':d['usage'].get('prompt_tokens'),'output':d['usage'].get('completion_tokens')}
            else:
                token=''.join(x.get('text','') for c in d.get('candidates',[]) for x in c.get('content',{}).get('parts',[]) if not x.get('thought'))
                finish_reason=(d.get('candidates') or [{}])[0].get('finishReason') or finish_reason
                if d.get('usageMetadata'): usage={'input':d['usageMetadata'].get('promptTokenCount'),'output':d['usageMetadata'].get('candidatesTokenCount')}
            if token: yield ('token',token)
    usage['finish_reason']=finish_reason
    usage['truncated']=finish_reason in ('length','MAX_TOKENS')
    yield ('usage',usage)
