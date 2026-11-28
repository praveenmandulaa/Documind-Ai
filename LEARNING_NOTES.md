# DocuMind AI — Learning Notes

This living guide explains Python, FastAPI, Generative AI, architecture, and security concepts as we build each phase—connecting new concepts to familiar **PHP / Laravel** patterns.

---

## Phase 1: Architecture, Environment & Foundations

### 1. What We Are Implementing
- A modular monolith project layout (`backend/`, `frontend/`, `infrastructure/`, `docs/`, `sample-data/`).
- An isolated **Python 3.13** virtual environment (`backend/.venv`) with pinned dependencies (`pyproject.toml`).
- A minimal **FastAPI** application (`create_app()` factory) with environment-based settings (`pydantic-settings`) and versioned `/api/v1/health` endpoints.
- A **React + TypeScript + Vite + Tailwind CSS** frontend workspace verified with automated tests and production builds.
- Git repository initialization with a strict `.gitignore` protecting secrets, uploaded documents, virtual environments, and build artifacts.

### 2. Why This Feature Is Required
Before writing authentication, database models, or AI pipelines, every production codebase needs:
- Reproducible dependency pinning so code behaves identically across local dev, CI, and Docker.
- Automated formatting, linting (`ruff`), static type checking (`mypy`), and unit tests (`pytest` / `vitest`) wired up from day one.
- Clean module boundaries so RAG logic, storage, and AI providers stay decoupled from HTTP routing.

### 3. How It Works Internally

#### ASGI (`Uvicorn` + `FastAPI`) vs. PHP-FPM (`Laravel`)
- **PHP/Laravel (PHP-FPM)**: Each HTTP request spawns or wakes a PHP worker process, boots the framework (or keeps opcache warm), executes synchronously, and tears down request state at the end. Blocking on an LLM API call ties up that PHP worker process for seconds.
- **Python (`ASGI` + `Uvicorn` + `FastAPI`)**: A long-lived event loop process runs in memory. `async def` endpoints yield control during network I/O (waiting for PostgreSQL, Redis, or an OpenAI/Gemini streaming response) so one process handles many concurrent I/O-bound requests. Note: CPU-heavy tasks (PDF OCR, local embeddings) still must be offloaded to background workers (Celery) or thread/process pools so they do not block the event loop.

#### Python Virtual Environments (`venv`) vs. `composer` (`vendor/`)
- In PHP, `composer install` places packages locally inside `./vendor/` per project.
- In Python, `pip` defaults to global site-packages unless isolated. `py -3.13 -m venv .venv` creates an isolated directory (`backend/.venv`) containing its own `python.exe` symlink/launcher and `site-packages/`. Keeping `.venv` inside `backend/` gives you Composer-like per-project isolation.

#### Pydantic v2 & Type Hints vs. Laravel Form Requests
- Laravel uses `FormRequest` classes with string validation rules (`'email' => 'required|email'`).
- **FastAPI + Pydantic v2** uses Python type annotations (`status: str`, `cors_origins: list[str]`) compiled into a **Rust-backed validator (`pydantic-core`)**. The same Pydantic class validates incoming JSON/env vars, generates the OpenAPI/Swagger schema automatically, and gives `mypy` static type safety before code even runs.

#### FastAPI `Depends` vs. Laravel Service Container
- Laravel resolves constructor/method dependencies via Reflection and Service Providers (`app()->make(...)`).
- FastAPI uses explicit **Dependency Injection (`Depends`)**:
  ```python
  settings: Annotated[Settings, Depends(get_settings)]
  ```
  `Annotated[T, Depends(fn)]` attaches metadata to type `T`. FastAPI calls `get_settings()` per request (or returns the `@lru_cache` singleton), injects it into the route, and allows `app.dependency_overrides[get_settings] = ...` in tests without global monkeypatching.

### 4. Why We Selected This Approach & Alternative Approaches
- **Selected**: Modular monolith with explicit `pyproject.toml` pins + `venv` + `create_app()` factory.
- **Alternatives**:
  - *Microservices from day one*: Rejected—adds inter-service HTTP/gRPC overhead, distributed debugging, and slower iteration before domain boundaries stabilize.
  - *Global Python / unpinned `requirements.txt`*: Rejected—causes "works on my machine" breakage, especially with Python 3.15 default on PATH vs Python 3.13 ML wheel compatibility.
  - *Flask instead of FastAPI*: Flask lacks native async ASGI streaming, automatic Pydantic OpenAPI generation, and built-in dependency injection.

### 5. Important Python Concepts (Phase 1)
- **Type Hints & `Annotated`**: Static contracts checked by `mypy` (`strict = true`) and inspected at runtime by Pydantic and FastAPI.
- **Decorators (`@router.get`, `@lru_cache`)**: Functions that wrap another function to register routes or memoize return values (`get_settings` caches the parsed `.env` object so disk isn't re-read on every request).
- **App Factory Pattern (`create_app()`)**: Returning a fresh `FastAPI` instance from a function makes isolated testing with custom `Settings` clean and avoids import-time side effects.
- **Context Managers (`with` - previewed in `TestClient` / DB sessions)**: Ensure deterministic cleanup of connections and file handles, analogous to `try/finally` or Laravel's transaction closures.

### 6. Important AI Concepts (Foundational Preview)
- **Why Python dominates AI**: Libraries like `PyTorch`, `SentenceTransformers`, `PyMuPDF`, and `LangChain` expose Python bindings over optimized C++/CUDA/Rust kernels.
- **LLM API Latency & Streaming**: Unlike typical <50 ms SQL queries, LLM completions take 1–15+ seconds and emit tokens incrementally. Designing around ASGI + SSE streaming + Celery background ingestion from Phase 1 prepares the architecture for both interactive chat and heavy document indexing.

### 7. Common Mistakes to Avoid
1. Running `python` blindly on Windows when multiple versions exist (`3.15` vs `3.13`)—always verify `sys.version_info` or use `.venv\Scripts\python.exe`.
2. Putting `Depends(get_settings)` directly as a default value without `Annotated`, triggering Ruff `B008` and awkward direct function calls in Python.
3. Committing `.env`, `.venv/`, or `node_modules/` to Git.
4. Mixing business logic directly inside FastAPI route handlers (the Python equivalent of fat Laravel Controllers).

### 8. Security Considerations (Phase 1)
- Secrets are excluded from Git via `.gitignore` and documented only as empty placeholders in `.env.example`.
- CORS origins are explicitly configured via `Settings.cors_origins` rather than hardcoded wildcards.
- External AI API keys are optional and disabled by default so no data leaves the environment unintentionally.

### 9. Performance Considerations (Phase 1)
- `@lru_cache` on `get_settings()` avoids re-parsing `.env` per request.
- Keeping heavy AI/document dependencies out of Phase 1 core keeps startup fast and container layers modular.

### 10. Real-World Business Use Cases
- Legal contract review portals, internal HR/SOP knowledge assistants, compliance audit Q&A, and engineering runbook search—all share the exact same Phase 1 foundation: strict tenant boundaries, reproducible environments, and clear separation between HTTP transport, background ingestion, and AI inference.
