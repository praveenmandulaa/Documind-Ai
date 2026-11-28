# DocuMind AI — Interview Questions & Answers

Curated technical interview questions mapped to each phase of DocuMind AI.

---

## Phase 1: Python Backend, FastAPI, Architecture & Environment

### Q1. Why did you choose FastAPI over Flask or Django for an enterprise AI/RAG backend?
**Answer:** FastAPI provides native ASGI async I/O (critical for concurrent LLM API calls and Server-Sent Events streaming), automatic request/response validation via Rust-backed Pydantic v2, built-in `Depends` dependency injection for clean testing/auth boundaries, and automatic OpenAPI 3.1 documentation. Django is great for admin-heavy monolithic CRUD, while FastAPI excels for typed API-first microservices and AI backends where streaming, schema validation, and async orchestration matter most.

### Q2. How does FastAPI's ASGI event loop differ from PHP-FPM, and when can async FastAPI still block?
**Answer:** PHP-FPM typically handles one request per worker process synchronously. FastAPI on Uvicorn runs an asynchronous event loop that multiplexes thousands of I/O-bound waits (`await` on DB, Redis, or HTTPX LLM calls) in a single process. However, **CPU-bound synchronous code** (like parsing a 200-page PDF or running local embedding inference inside an `async def` route) blocks the entire event loop! That is why DocuMind AI offloads heavy document extraction and embedding generation to **Celery workers** and keeps FastAPI focused on async I/O and orchestration.

### Q3. Why build DocuMind AI as a modular monolith instead of microservices from day one?
**Answer:** Microservices introduce network latency, distributed failure modes, schema versioning overhead, and complex local debugging before domain boundaries are proven. A **modular monolith** enforces clean separation at the code level (API routers -> Services -> Repositories -> AI Provider interfaces) within one deployable backend, while keeping clear seams so CPU-heavy document ingestion (`workers/` + `processors/`) or AI inference can later be extracted into independent services without rewriting business logic.

### Q4. Why is `Annotated[Settings, Depends(get_settings)]` preferred over `settings: Settings = Depends(get_settings)`?
**Answer:** Putting `Depends(...)` as a Python default argument executes a function call at module import/definition time (flagged by Ruff rule `B008`) and breaks calling the function directly in unit tests without passing `settings`. Using `typing.Annotated` keeps the function signature clean for direct Python calls, lets static type checkers (`mypy`) see the exact `Settings` type, and gives FastAPI the metadata it needs to inject the dependency at runtime.

### Q5. Why pin dependencies and lock Python to 3.13 instead of using the newest Python release (e.g., 3.15)?
**Answer:** AI and document-processing ecosystems rely heavily on compiled C/C++/Rust extensions (`pydantic-core`, `PyMuPDF`, `numpy`, `torch`, `pgvector`/`psycopg`). Bleeding-edge Python versions often lack prebuilt binary wheels for months, causing fragile source-build failures. Pinning Python 3.13 (`>=3.13,<3.14`) and exact dependency versions in `pyproject.toml` guarantees reproducible builds across local Windows development, CI, and Linux Docker containers.
