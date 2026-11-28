# DocuMind AI — Development Plan & Technology Compatibility

## 1. Technology Compatibility Assessment (Inspected Environment)

| Component | Detected / Selected | Compatibility & Notes |
| --- | --- | --- |
| Operating System | Windows | PowerShell terminal; Docker Desktop installed (daemon stopped during Phase 1 check) |
| Python | **Python 3.13.14** (`py -3.13`) | Default `python` on PATH is 3.15.2; all backend tooling explicitly uses `py -3.13` and `backend/.venv` (`>=3.13,<3.14`) for maximum wheel availability across ML/document libraries |
| Package Manager | `venv` + `pip 26.3` (`uv` not installed) | Using standard `venv` with pinned `pyproject.toml` dependencies; compatible with `uv` if installed later |
| Backend Core | FastAPI `0.165.0`, Pydantic `2.14.4`, Pydantic Settings `2.16.3`, HTTPX `0.29.0` | Verified installed and passing tests on Python 3.13.14 |
| Backend Quality | Ruff `0.17.6`, Mypy `2.4.1`, Pytest `9.2.0` | Configured in `backend/pyproject.toml` with strict typing |
| Frontend Runtime | Node.js `v24.22.1`, npm `11.19.1` | Verified installed; using React, TypeScript, Vite, Tailwind CSS |
| Database | PostgreSQL `18.6` CLI (`psql`) + `pgvector` (Docker in Phase 2+) | Local `psql` client detected; containerized PostgreSQL + `pgvector` planned for consistent vector extension support |
| Version Control | Git `2.56.0.windows.3` | Initialized in `E:\Projects\documind-ai` |
| Local LLM (Optional) | Ollama (not currently installed on PATH) | Optional in Phase 9 via HTTP adapter or Docker service |

### Python 3.13 Risk Mitigation Notes
- Some heavy ML/OCR packages (`sentence-transformers`, `torch`, `pytesseract`) release wheels slightly behind bleeding-edge Python versions (`3.15` would break many C-extension wheels; `3.13` has mature binary wheels). We pin exact versions phase-by-phase as each dependency group is introduced.

---

## 2. Phase-by-Phase Roadmap (Phases 1–15)

| Phase | Name | Primary Deliverables | Gate / Verification |
| --- | --- | --- | --- |
| **1** | Architecture & Environment Setup | Directory tree, Git, `.gitignore`, Python 3.13 venv, FastAPI `/health`, React + TS + Tailwind shell, initial docs | `ruff`, `mypy`, `pytest`, frontend `build` + `test`, both apps start cleanly |
| **2** | Backend Foundation | Settings validation, structured JSON logging, correlation ID middleware, SQLAlchemy 2.x async/sync engine, PostgreSQL + `pgvector`, Alembic initial migrations, central exception handlers, readiness check | Migration up/down + DB health integration test |
| **3** | Auth & Workspaces | Argon2id password hashing, JWT access + rotating refresh tokens, RBAC (`super_admin`, `workspace_admin`, `member`, `viewer`), workspace CRUD & membership isolation | Auth + cross-workspace isolation tests pass |
| **4** | Document Management | Storage abstraction (local disk / S3-ready), multipart upload, magic-byte & size validation, SHA-256 deduplication, metadata, versioning, soft delete | Upload, validation, duplicate & tenant tests |
| **5** | Document Processing | Extractors (`PyMuPDF`, `python-docx`, `pandas`/`openpyxl`, `BeautifulSoup`, optional OCR), text normalization, page/section metadata, Celery + Redis pipeline with retries | Worker pipeline integration tests |
| **6** | Embeddings & Vector DB | Chunking strategies (fixed, recursive, paragraph, token), local SentenceTransformers + external embedding adapter, `pgvector` HNSW index, model/dimension guard | Chunking + embedding + vector search tests |
| **7** | Semantic & Hybrid Search | `pgvector` cosine search + PostgreSQL `tsvector` FTS + Reciprocal Rank Fusion (RRF), metadata filters, reranking, retrieval metrics | Retrieval precision/recall unit & integration tests |
| **8** | RAG Pipeline | Query normalization/rewriting, token-budget context builder, grounded prompt templates, citation validation, unanswerable detection, prompt-injection defense | RAG pipeline & hallucination/injection tests |
| **9** | Multi-Provider AI | Unified `AIProvider` interface, OpenAI, Gemini, and Ollama adapters, SSE streaming, retries/rate-limits, token/latency/cost tracking | Mocked provider tests + optional live test marker |
| **10** | React Application | Enterprise design system (light/dark, Indigo/Slate/Cyan), auth flows, dashboard, document library, drag-and-drop upload, knowledge base CRUD | Component tests + build + lint |
| **11** | AI Chat & Document Tools | SSE streaming chat UI, Markdown + safe rendering, citation drawer & document preview, summarization, document comparison, structured JSON extraction, export | Chat UI + streaming + tool integration tests |
| **12** | Analytics & Administration | Real-data analytics charts (Recharts), token/cost/latency metrics, user & workspace admin, audit log viewer, Celery job monitor | Admin RBAC + analytics API/UI tests |
| **13** | Testing, Evaluation & Security | Reproducible RAG eval dataset (`Recall@K`, MRR, groundedness, unanswerable, prompt injection), Playwright E2E, tenant leakage audit, >=85% core backend coverage | Full test suite + evaluation report |
| **14** | Docker, CI/CD & Portfolio | Multi-service `docker-compose.yml` (API, worker, frontend, Postgres+pgvector, Redis, Nginx), GitHub Actions CI, cloud deployment guide, screenshots & resume/interview kit | Clean compose up + CI checks pass |
| **15** | Optional Advanced AI | Only after core stability: LangGraph workflows, multi-agent analysis, human-in-the-loop, MCP tools, multimodal/OCR, Graph RAG, caching | Scoped per approved sub-proposal |
