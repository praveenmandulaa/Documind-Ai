"""Opt-in metadata-only traces. No question, answer, user ID or document text."""
import os, logging
from uuid import uuid4
from datetime import datetime, timezone

def enabled(consent):
    return bool(consent and os.getenv('DOCUMIND_TRACE_ENABLED')=='true' and os.getenv('LANGSMITH_API_KEY'))

def report(consent,started,provider,mode,strategy,duration,usage,status):
    if not enabled(consent): return
    try:
        from langsmith import Client
        client=Client(timeout_ms=5000,auto_batch_tracing=False)
        client.create_run(name='documind-chat',run_type='chain',id=uuid4(),project_name=os.getenv('LANGSMITH_PROJECT','DocuMind-AI-V4.4.1'),start_time=started,end_time=datetime.now(timezone.utc),inputs={'provider':provider,'mode':mode,'strategy':strategy},outputs={'duration_ms':duration,'input_tokens':usage.get('input'),'output_tokens':usage.get('output'),'status':status})
    except Exception:
        logging.getLogger(__name__).warning('Optional LangSmith trace failed')
