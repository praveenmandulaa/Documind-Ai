# DocuMind AI V4.5 | Local setup guide

## Prerequisites
Windows PowerShell, Git, Docker Desktop with Linux containers, internet for first image/model downloads. Python 3.12 is inside the backend image; host Python 3.12 is needed only for optional RAGAS evaluation. Keep optional cross-encoder disabled on low-memory machines. Start Docker Desktop before running commands.

## 1. Obtain source
For a fresh installation, clone the repository and select the V4.5 tag if it exists. Alternatively extract the V4.5 source archive into your project directory. For an existing installation, retain .env and named volumes.
```powershell
git clone https://github.com/praveenmandulaa/documind-ai.git
Set-Location documind-ai
git tag --list v4.5.0
# If the tag exists:
git checkout v4.5.0
```

## 2. Configure environment
```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```
Set JWT_SECRET to a strong random secret (at least 32 characters), DB_PASSWORD to a URL-safe password for a new database, DOCUMIND_ENV=development. Keep existing database password for an existing volume. Optional GEMINI_API_KEY and OPENAI_API_KEY enable external providers. Never commit .env. Defaults: OLLAMA_MODEL=qwen2.5:0.5b, GEMINI_MODEL=gemini-3.1-flash-lite. Provider availability and quota can change.

## 3. Apply V4.5 lockfile fix if needed
```powershell
(Get-Content frontend\.dockerignore) |
  Where-Object { $_.Trim() -ne 'package-lock.json' } |
  Set-Content frontend\.dockerignore -Encoding ASCII
Test-Path frontend\package-lock.json
```
Expected True. If absent, restore the tracked lockfile; only regenerate with npm install --package-lock-only inside frontend if intentionally updating dependencies. Keep npm ci in the Dockerfile.

## 4. Start services
```powershell
docker compose up -d --build
docker compose exec ollama ollama pull qwen2.5:0.5b
docker compose ps
docker compose exec backend alembic current
```
Expected database and backend healthy, frontend and Ollama running, migration 0005 (head). Startup performs migrations; if migration fails, inspect backend logs before changing anything.

## 5. Verify and use
```powershell
docker compose exec backend pip check
docker compose exec backend pytest -v
Invoke-RestMethod http://localhost:8000/api/health
Invoke-RestMethod http://localhost:8000/api/live
Invoke-RestMethod http://localhost:8000/api/ready
```
Expected 58 passing tests, ok/ok/ready. Open http://localhost:3000, register, sign in, upload a non-sensitive PDF, select it, choose Ollama or configured Gemini, test provider and ask a question. Try Advanced RAG, summary, comparison, MCP tools and vision (with consent). Use http://localhost:8000/docs for local API schemas.

## 6. Optional evaluation and tracing
```powershell
py -3.12 -m venv .venv-eval
.\.venv-eval\Scripts\python.exe -m pip install -r evaluation\requirements.txt
.\.venv-eval\Scripts\python.exe -m pip check
# Set GEMINI_API_KEY securely in the current shell first.
.\.venv-eval\Scripts\python.exe evaluation\run.py evaluation\sample.json --provider gemini --allow-cloud --output evaluation-results.json
```
Use synthetic data. Add --trace only after setting LANGSMITH_API_KEY securely and accepting external dataset tracing. Live chat tracing separately requires DOCUMIND_TRACE_ENABLED=true and LANGSMITH_API_KEY in .env, backend recreation and per-request consent. Keep DOCUMIND_CROSS_ENCODER_ENABLED=false unless intentionally testing reranking.

## 7. Troubleshooting
| Symptom | Action |
|---|---|
| package-lock.json not found in Docker | Remove its exclusion from frontend/.dockerignore; verify file exists; rebuild. |
| Backend not running | docker compose ps -a; docker compose logs --tail=100 backend; resolve build/startup error. |
| DB authentication fails | Use existing DB_PASSWORD; changing .env alone does not rotate a stored PostgreSQL password. |
| Ollama model missing | docker compose up -d ollama; docker compose exec ollama ollama list; pull configured model. |
| Gemini 503 or timeout | Retry later or choose available provider/model; do not assume quota or availability. |
| OpenAI 429 | Check API quota/billing; use configured alternative. |
| Vision original missing | Reattach the exact original file; select document/page and grant consent. |
| Slow CPU generation | Use small Ollama model, disable optional reranker, reduce concurrent work. |
| Expired session | Sign in again. |
| CI security scan fails | Review dependency findings; do not bypass security gates blindly. |

## 8. Stop and restart safely
```powershell
docker compose stop
docker compose up -d
```
Do not use docker compose down -v unless intentionally deleting stored data. For an upgrade rebuild backend/frontend with docker compose up -d --build backend frontend. Verify migration, tests and UI again.

## 9. GitHub publication
Check git status and git diff --check; stage only intended source and documentation. Verify no secrets, private screenshots or datasets are staged. Push the current branch and inspect GitHub Actions. Create a release tag only after successful checks. This project is local/GitHub learning only; the optional production overlay is not a public deployment guide.
