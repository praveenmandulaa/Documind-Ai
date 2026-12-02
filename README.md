# DocuMind AI — runnable MVP source

Local development only. Docker Desktop must be running in Linux containers mode. From PowerShell in the extracted folder:

```powershell
Copy-Item .env.example .env
$secret = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
(Get-Content .env) -replace 'replace-with-random-secret', $secret | Set-Content .env -Encoding ascii
docker compose up --build -d
docker compose exec ollama ollama pull qwen2.5:3b
docker compose logs -f backend
```
Open http://localhost:3000. API docs: http://localhost:8000/docs. Register, upload sample.txt, wait for the embedding model download, then ask a question. CPU inference may be slow. OpenAI/Gemini are optional: edit .env, recreate backend, and explicitly select provider; retrieved text is sent to that provider. Model IDs may need updating. No external API keys are needed for Ollama.

Tests: `docker compose exec backend pytest -q`. Stop: `docker compose down` (preserves data). Never use `down -v` unless intentionally deleting data.

Architecture: React -> nginx -> FastAPI -> PostgreSQL/pgvector; local SentenceTransformer generates 384-dimensional embeddings; cosine retrieval selects up to five chunks; Ollama or optional cloud LLM generates an answer. Sources are retrieved evidence, not verified model citations. Similarity threshold is heuristic. User ownership filters all document retrieval. Uploads are synchronous and store extracted chunks, not original files. History is per user; deleting documents does not erase prior history.

Limitations: MVP, not production-ready. No Alembic, Celery, Redis, workspaces/RBAC, refresh tokens, OCR, XLSX, original preview, streaming, hybrid retrieval, reranking, verified citations, analytics, agents, CI/CD or full integration/security tests. Prompt injection mitigation is only a prompt instruction. No rate limiting or production TLS. Use synthetic documents only. Dependency resolution and Docker startup have not been verified in the build environment. Python 3.12 chosen for ML compatibility. First startup requires internet and several GB of disk space. Use Docker logs for troubleshooting.

## V4.3 vision foundation
See [V4.3 upgrade](V4.3-UPGRADE.md) for scope, consent and testing.

## V4.3.1
Bounded automatic visual routing, request-scoped consent, two-page MCP analysis and text/visual evidence fusion. See V4.3.1-UPGRADE.md.

## V4.4
See [V4.4 upgrade](V4.4-UPGRADE.md) for optional advanced retrieval, local reference metrics and isolated RAGAS/LangSmith evaluation.

## V4.4.1
See [upgrade instructions](V4.4.1-UPGRADE.md).

## V4.5
See [V4.5-UPGRADE.md](V4.5-UPGRADE.md) for production readiness controls, CI and limitations.
