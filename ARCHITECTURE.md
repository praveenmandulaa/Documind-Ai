# DocuMind AI — System & Database Architecture

## 1. Architectural Style: Modular Monolith

DocuMind AI is built as a **modular monolith** with explicit internal module boundaries, dependency injection, and interface-driven AI/storage abstractions.

Why a modular monolith first:
- **Velocity & Operational Simplicity**: One deployable API service + Celery worker + PostgreSQL/pgvector + Redis, avoiding distributed-tracing and network-serialization overhead during core feature development.
- **Clear Extraction Seams**: Domain modules (`auth`, `workspaces`, `documents`, `knowledge_bases`, `ai`, `chat`, `analytics`, `admin`) communicate through service interfaces and typed Pydantic schemas rather than reaching into each other's ORM internals, enabling future extraction of document processing or AI inference into standalone microservices if throughput demands it.

### Backend Layering (FastAPI)

```text
HTTP Request
   │
   ▼
API Layer (app/api/v1/)          ── Request parsing, Pydantic validation, auth/RBAC dependencies
   │
   ▼
Service Layer (app/services/)    ── Business logic, transaction boundaries, workspace authorization
   │
   ├─► Repository Layer (app/repositories/) ── SQLAlchemy 2.x queries & tenant-scoped persistence
   ├─► AI Layer (app/ai/)                   ── Provider adapters, embeddings, hybrid retrieval, RAG pipelines
   └─► Workers (app/workers/)               ── Celery async jobs (extraction, chunking, embedding)
```

---

## 2. System Architecture Diagram

```mermaid
flowchart LR
    User["User Browser (React + TypeScript + Vite)"]
    Nginx["Nginx Reverse Proxy"]
    API["FastAPI Backend (/api/v1)"]
    Auth["Auth & RBAC Module"]
    Services["Domain Services (Workspaces, KBs, Docs, Chat, Analytics)"]
    RAG["RAG Pipeline (Query -> Hybrid Retrieval -> Rerank -> Context -> Prompt -> Citations)"]
    Providers["AI Provider Abstraction (OpenAI / Gemini / Ollama)"]
    Embed["Embedding Service (Local SentenceTransformers / External API)"]
    Worker["Celery Background Workers"]
    Processors["Document Processors (PyMuPDF, python-docx, Pandas, BS4, OCR)"]
    PG["PostgreSQL + pgvector (Relational + FTS + Vector Index)"]
    Redis["Redis (Broker, Result Backend, Cache, Rate Limits)"]
    Storage["Storage Abstraction (Local Disk / S3-Compatible)"]

    User --> Nginx
    Nginx --> API
    API --> Auth
    API --> Services
    Services --> RAG
    RAG --> Embed
    RAG --> PG
    RAG --> Providers
    Services --> Storage
    Services --> Redis
    Redis --> Worker
    Worker --> Processors
    Worker --> Storage
    Worker --> Embed
    Worker --> PG
```

---

## 3. Initial Database Design (Normalized Schema)

All tenant-owned tables carry `workspace_id` (or join cleanly through a workspace-scoped parent) and enforce workspace-level isolation at both the query/repository layer and authorization layer.

### Core Tables Overview (22 Entities)

| Domain | Tables |
| --- | --- |
| Identity & Access | `users`, `roles`, `workspaces`, `workspace_members`, `refresh_tokens` |
| Knowledge & Documents | `knowledge_bases`, `knowledge_base_documents`, `documents`, `document_versions`, `document_chunks`, `document_embeddings`, `processing_jobs` |
| Conversational RAG | `conversations`, `messages`, `message_citations`, `user_feedback` |
| AI Governance & Telemetry | `ai_providers`, `ai_models`, `ai_usage_logs`, `audit_logs` |
| AI Evaluation | `evaluation_datasets`, `evaluation_results` |

### Key Indexing & Constraints Strategy

- **Primary Keys**: UUID (`UUIDv4` or `UUIDv7`) on all primary tables to prevent sequential ID enumeration across tenants.
- **Unique Constraints**:
  - `users.email` (unique, case-insensitive index)
  - `roles.name` (unique: `super_admin`, `workspace_admin`, `member`, `viewer`)
  - `workspaces.slug` (unique)
  - `workspace_members (workspace_id, user_id)` (composite unique)
  - `knowledge_base_documents (knowledge_base_id, document_id)` (composite unique)
  - `documents (workspace_id, file_hash, deleted_at)` / deduplication index per workspace
  - `document_versions (document_id, version_number)` (composite unique)
- **Full-Text Search Index**: `GIN` index on `document_chunks.search_vector` (`tsvector`) for PostgreSQL keyword search.
- **Vector Index**: `HNSW` (cosine distance `vector_cosine_ops`) on `document_embeddings.embedding` partitioned or filtered by `embedding_model_id` and `dimensions` so incompatible embedding spaces are never mixed in the same index scan.
- **Deletion & Retention Policies**:
  - Soft delete (`deleted_at`) on `workspaces`, `documents`, and `conversations` with deterministic cascade/purge jobs that remove raw files from storage, chunks, and embeddings on retention expiry or explicit hard delete.
  - `audit_logs` and `ai_usage_logs` are append-only with configurable retention windows.

---

## 4. Database Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o{ workspace_members : belongs_to
    roles ||--o{ workspace_members : assigns
    workspaces ||--o{ workspace_members : has
    users ||--o{ refresh_tokens : owns

    workspaces ||--o{ knowledge_bases : owns
    workspaces ||--o{ documents : owns
    knowledge_bases ||--o{ knowledge_base_documents : links
    documents ||--o{ knowledge_base_documents : linked_in

    documents ||--o{ document_versions : has
    document_versions ||--o{ document_chunks : splits_into
    document_chunks ||--o{ document_embeddings : embeds_to
    documents ||--o{ processing_jobs : tracks

    workspaces ||--o{ conversations : scopes
    users ||--o{ conversations : creates
    knowledge_bases ||--o{ conversations : grounds
    conversations ||--o{ messages : contains
    messages ||--o{ message_citations : cites
    document_chunks ||--o{ message_citations : referenced_by
    messages ||--o{ user_feedback : receives

    ai_providers ||--o{ ai_models : provides
    ai_models ||--o{ document_embeddings : generated_by
    ai_models ||--o{ ai_usage_logs : metered_on
    workspaces ||--o{ ai_usage_logs : billed_to
    users ||--o{ ai_usage_logs : triggered_by

    workspaces ||--o{ audit_logs : records
    users ||--o{ audit_logs : actor

    workspaces ||--o{ evaluation_datasets : owns
    evaluation_datasets ||--o{ evaluation_results : produces
    ai_models ||--o{ evaluation_results : evaluated_on
```

---

## 5. Multi-Provider & Embedding Safety Rules

1. **Separate Embedding vs. Generation Providers**: Changing the chat LLM (e.g., Ollama -> Gemini -> OpenAI) does not invalidate stored vector embeddings.
2. **Embedding Space Compatibility Guard**: Every `document_embeddings` row records `ai_model_id` (and model version + dimensions). Queries only search embeddings generated by the active index's compatible model and dimension size.
3. **Explicit Cloud Opt-In**: External providers (`OpenAI`, `Gemini`) remain disabled until credentials are configured and the workspace/user explicitly selects them; private workspace documents are never silently routed to external APIs.
