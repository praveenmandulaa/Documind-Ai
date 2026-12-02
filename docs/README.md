# DocuMind AI | V4.5

**Intelligent document assistant — local learning and GitHub portfolio project**  
Baseline: 2 December 2026 | Python 3.12 | 58 passing tests | Alembic 0005

## Purpose and objectives
DocuMind AI turns uploaded documents into a searchable personal knowledge base. Users can ask questions, summarize or compare documents, inspect evidence and analyze scanned pages or images. The project demonstrates full-stack Python engineering, retrieval-augmented generation (RAG), tool orchestration, evaluation and secure local container operation. It is not a publicly deployed service or a production-certified system.

## Architecture
```mermaid
flowchart TD
 U[React workspace] --> N[Nginx same-origin proxy]
 N --> F[FastAPI authentication and APIs]
 F --> I[Document extraction / OCR]
 I --> E[MiniLM embeddings]
 E --> D[(PostgreSQL + pgvector)]
 F --> G[LangGraph workflow router]
 G --> R[Hybrid / advanced retrieval]
 R --> D
 G --> M[MCP stdio tools]
 M --> D
 G --> V[Gemini vision with consent]
 R --> P[LLM provider adapter]
 M --> P
 V --> P
 P --> S[NDJSON streaming and saved answers]
 S --> U
 F --> Q[Evaluation history]
 Q --> D
```
The browser calls FastAPI through Nginx. PostgreSQL stores accounts, document metadata, chunks, vectors, conversations and evaluation results. Ollama runs locally; Gemini and OpenAI are optional external providers. LangGraph selects a workflow; LangChain Core wraps generation streams. The separate RAGAS runner evaluates exported datasets, with optional LangSmith tracing.

## Technology stack
| Layer | Technology and purpose |
|---|---|
| Backend | Python 3.12, FastAPI 0.115.12, Uvicorn 0.34.2; REST and streaming APIs |
| Validation | Pydantic 2.11.7, pydantic-settings 2.10.1; typed request and agent schemas |
| Frontend | React 18.3.1, TypeScript 5.8.3, Vite 6.3.5; interactive workspace |
| Rendering | react-markdown, remark-gfm, rehype-highlight, highlight.js; formatted answers |
| Database | PostgreSQL 16, pgvector, psycopg 3.2.9; relational and vector queries |
| Migrations | SQLAlchemy 2.0.41, Alembic 1.15.2; database evolution and connectivity |
| Embeddings | sentence-transformers 4.1.0, CPU PyTorch, all-MiniLM-L6-v2; 384-dimensional vectors |
| Orchestration | langchain-core 0.3.79, langgraph 0.6.11; streaming and routing |
| Providers | Ollama qwen2.5:0.5b, Gemini (default gemini-3.1-flash-lite), OpenAI; generation via HTTPX 0.28.1 |
| Document processing | pypdf 5.5.0, python-docx 1.1.2, PyMuPDF 1.26.5; PDF/DOCX/text extraction and rendering |
| OCR and images | Tesseract English, pytesseract 0.3.13, Pillow 11.3.0; scanned text and image preparation |
| Tool protocol | MCP Python SDK 1.12.4; owner-scoped stdio tool discovery and invocation |
| Authentication | PyJWT 2.10.1, Argon2-cffi 23.1.0; signed tokens and password hashing |
| Evaluation | RAGAS 0.2.15, LangSmith, langchain-google-genai, langchain-openai; optional separate evaluation environment |
| DevOps | Docker Compose, Nginx, GitHub Actions, Ruff, Bandit, pip-audit, Trivy, npm audit |
| Testing | pytest 8.3.5, FastAPI TestClient; regression tests |

## Modules and functions
| Module | What it does |
|---|---|
| Authentication | Registers users, hashes passwords, issues JWTs and protects owner-scoped APIs. |
| Document management | Uploads, lists, previews and deletes documents; detects duplicate files by owner and hash. |
| Extraction and OCR | Extracts PDF, DOCX and text; uses Tesseract for scanned pages and supported images. |
| Embedding and indexing | Splits text into chunks and stores 384-dimensional semantic vectors and searchable text. |
| Standard RAG | Retrieves owner-scoped semantic and lexical matches, fuses ranks, builds context and generates cited answers. |
| Advanced RAG | Deterministic query variants, hybrid ranking, same-page neighboring context, optional cross-encoder reranking. |
| Workflow routing | LangGraph selects RAG, summary, comparison, tools, agent or multimodal paths; bounded history provides context. |
| Provider adapter | Streams Ollama, Gemini or OpenAI responses; exposes provider testing and bounded retry behavior. |
| MCP tools | Discovers and invokes nine read-only tools in an owner-scoped subprocess. |
| Agent | Validates tool decisions, limits attempts, avoids duplicate calls, reports progress and falls back to RAG. |
| Vision | Renders a selected original page/image and sends it to Gemini only with explicit consent; supports questions, tables and invoices. |
| Multimodal fusion | Combines up to two selected visual pages with retrieved text evidence and records source types. |
| Conversation workspace | Creates, renames, deletes and clears chats; streams Markdown, displays citations, metrics and progress; supports themes. |
| Evaluation | Stores deterministic scores, exports datasets, imports four RAGAS metrics and shows history. |
| Observability | Optional consent-based metadata-only live LangSmith tracing; separate evaluation tracing may include dataset text. |
| Security middleware | Request IDs, security headers, bounded in-memory rate limits, structured request logs, liveness/readiness checks. |
| CI/CD foundation | Builds and tests backend and frontend, audits dependencies and scans backend image; no automatic live deployment. |

## How the AI works
**Ingestion:** upload -> validate and hash -> extract text/OCR -> chunk -> embed -> store in PostgreSQL. Supported visual originals are stored as binary data for later page analysis. Older documents may need the exact original reattached. Limits include 10 MB upload, 100 PDF pages, up to 10 scanned pages and 16 million image pixels.

**Question answering:** authenticate -> scope documents to owner -> select workflow -> retrieve evidence -> construct prompt -> stream provider response -> persist answer, citations and metrics. Hybrid search combines vector similarity and PostgreSQL full-text search using reciprocal rank fusion (RRF). Advanced retrieval adds up to three deterministic variants and neighboring chunks; it is not LLM query rewriting or a true parent-child index. Citations identify retrieved evidence but do not guarantee factual entailment.

**MCP:** list_documents, count_documents, search_documents, analyze_document, get_document_metadata, get_document_chunks, compare_documents, get_document_statistics, analyze_visual_page. Tools are read-only; visual calls require consent. Agent decisions use validated structured output, not provider-native function calling. Cancellation is cooperative, not a guaranteed hard stop of every worker.

**Multimodal:** a selected document and consent are required. Gemini receives rendered JPEG evidence; the final text provider may differ. Visual and textual evidence are fused with source labels. No visual vector index or cross-document visual comparison is implemented.

**Evaluation:** deterministic metrics are separate from RAGAS faithfulness, answer relevancy, context precision and context recall. RAGAS is an optional external runner; imported scores are client-supplied. LangSmith live traces are opt-in metadata summaries, not full agent span trees. A prior one-sample RAGAS run succeeded; it is not a representative benchmark.

## Database design
| Table | Function |
|---|---|
| users | Unique email and hashed password |
| documents | Owner, name, hash and nullable original binary; unique owner/hash |
| chunks | Document FK, page, content, vector(384); cascade on document deletion |
| conversations | Owner and title |
| messages | Owner, conversation, question, answer, sources JSON, provider, model, duration, usage and workflow metadata |
| evaluation_runs | Owner, message FK, method, metrics, strategy, duration, usage, creation time; cascade on message deletion |

Migration history: 0001 core tables; 0002 conversations and message metrics; 0003 full-text index and workflow metadata; 0004 original visual binaries; 0005 evaluation history. V4.5 does not add a migration.

## API overview
| Method and path | Purpose |
|---|---|
| POST /api/register, /api/login | Account creation and token issuance |
| GET, POST /api/documents | List or upload documents |
| DELETE /api/documents/{did} | Delete owned document |
| GET /api/documents/{did}/preview, /analysis | Text preview and structured analysis |
| POST /api/documents/{did}/original | Reattach matching original |
| GET /api/documents/{did}/visual/{page} | Authenticated rendered page |
| POST /api/documents/{did}/vision | Consent-based visual analysis |
| GET, POST /api/conversations | List/create chats |
| PATCH, DELETE /api/conversations/{cid} | Rename/delete chat |
| DELETE /api/conversations | Clear owned chats |
| GET /api/history | Saved messages and evidence |
| POST /api/chat/stream | NDJSON streamed response |
| GET /api/providers; POST /api/providers/test | Provider configuration and test |
| GET /api/mcp/tools; POST /api/mcp/invoke | Tool discovery and invocation |
| GET, POST /api/evaluation | History and deterministic evaluation |
| GET /api/evaluation/{mid}/dataset | Export evaluation sample |
| POST /api/evaluation/import | Import RAGAS scores |
| DELETE /api/evaluation/{eid} | Delete owned evaluation |
| GET /api/health, /api/live, /api/ready | Health, liveness, database readiness |

Protected endpoints use Authorization: Bearer TOKEN. Local OpenAPI is available at http://localhost:8000/docs in development mode.

## Security and limitations
JWT and Argon2, owner-scoped retrieval and tools, explicit cloud vision consent, loopback-only published ports, Nginx CSP, request IDs and rate limits are implemented. The rate limiter is per immediate peer and process (auth 20/min, chat 30/min, other API 240/min); proxied clients share a bucket. JWT is in localStorage; backend runs as root; originals are not application-encrypted at rest. No local TLS/HSTS, distributed rate limiting or production certification. Do not commit .env, API keys, private documents, evaluation datasets or model caches. Cloud providers receive selected prompt/evidence; use synthetic or authorized content.

## Validation and development history
Actual local Docker transcript: both images built, npm ci and Vite build succeeded, backend and database healthy, Alembic 0005 (head), pip check clean, 58 tests passed in 7.46 seconds with one non-blocking Starlette/AnyIO deprecation warning. Health and liveness returned ok; readiness returned ready. User checklist marks 22/22 checks complete, including CI; remote CI was not independently inspected.

| Release | Main milestone |
|---|---|
| V1–V2 | Core RAG, accounts, conversations, streaming and metrics |
| V3–V3.0.1 | LangChain Core, LangGraph, hybrid retrieval and provider reliability |
| V4–V4.1 | OCR, structured document analysis and MCP |
| V4.2–V4.2.1 | Bounded agent execution, progress, cancellation and fallback |
| V4.3–V4.3.1 | Vision and multimodal evidence fusion |
| V4.4–V4.4.1 | Advanced RAG, reranking, evaluation and tracing |
| V4.4.2 | Cleaner workspace and owner-scoped clear-chat action |
| V4.5 | Security middleware, readiness, lockfile builds and CI foundation |

## Screenshots
Actual historical captures supplied during development; browser chrome cropped where appropriate. They show earlier releases, not a newly captured V4.5 UI. Review for private document names or content before public GitHub publication.

### 01-login

![Historical application capture](screenshots/01-login.png)

### 02-provider-selection

![Historical application capture](screenshots/02-provider-selection.png)

### 03-gemini-answer

![Historical application capture](screenshots/03-gemini-answer.png)

### 04-chat-workspace

![Historical application capture](screenshots/04-chat-workspace.png)

### 05-agent-workspace

![Historical application capture](screenshots/05-agent-workspace.png)

### 06-document-answer

![Historical application capture](screenshots/06-document-answer.png)

### 07-clean-workspace

![Historical application capture](screenshots/07-clean-workspace.png)

## Roadmap (not implemented in V4.5)
Redis caching and distributed limits; Celery/Flower background jobs and WebSockets; RBAC and multi-tenancy; MinIO/S3; Prometheus/Grafana/OpenTelemetry; multi-agent supervisor, verification and human approval. AWS, Kubernetes and Terraform are learning/reference topics only, not live deployment commitments.

## Setup and sources
See [SETUP_GUIDE.md](SETUP_GUIDE.md). Documentation is based on the available V4.5 source tree/archive, upgrade notes, supplied screenshots and 2 December 2026 Docker/test transcript. The larger later source upload could not be opened as a valid ZIP in this environment; no later source changes are asserted. The V4.5 Docker ignore fix is documented in the setup guide. Repository: https://github.com/praveenmandulaa/documind-ai
