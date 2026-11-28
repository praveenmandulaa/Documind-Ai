# DocuMind AI — Security Architecture & Controls

Security is designed into DocuMind AI from Phase 1 rather than bolted on later.

## 1. Threat Model & Core Guarantees

1. **Multi-Tenant Data Isolation**:
   - Every document, knowledge base, chunk, embedding, conversation, and usage log is scoped to a `workspace_id`.
   - Repositories require explicit `workspace_id` filtering on reads/updates/deletes; authorization checks verify membership and role before any service operation executes.
   - Automated cross-workspace leakage tests will be added in Phase 3 and extended in Phases 4–13.

2. **Untrusted Document & Prompt Injection Defense**:
   - Uploaded documents and retrieved chunks are treated strictly as **untrusted data**, never executable instructions.
   - System prompts explicitly delimit retrieved context and instruct the model to ignore commands embedded in documents.
   - AI outputs are never executed as shell commands, SQL, or unsanitized HTML.

3. **Authentication & Session Security (Phase 3)**:
   - Passwords hashed with **Argon2id** (via `argon2-cffi` / `pwdlib`).
   - Short-lived JWT access tokens + opaque/hashed refresh tokens stored in `refresh_tokens` with **refresh token rotation** and reuse-detection revocation.
   - RBAC roles: `super_admin`, `workspace_admin`, `member`, `viewer`.

4. **Upload & Storage Security (Phase 4)**:
   - Enforce maximum file size limits, extension allowlists, and content/MIME verification (not trusting client filenames or `Content-Type` headers alone).
   - Store files using generated UUID keys rather than user-supplied paths to eliminate **path traversal**.
   - Deduplicate via SHA-256 hashing scoped per workspace.

5. **API, Transport & Frontend Hardening**:
   - Strict CORS origins configured via environment variables (no wildcard `*` with credentials).
   - Rate limiting on auth and AI endpoints backed by Redis (Phase 3/5+).
   - Safe Markdown rendering in React (no raw HTML injection / `dangerouslySetInnerHTML` without strict sanitization).
   - SQL injection prevented via SQLAlchemy parameterized queries and strict Pydantic input schemas.

6. **Secrets & External AI Privacy**:
   - Secrets are loaded solely via environment variables; `.env` is gitignored and never committed.
   - External AI providers (OpenAI, Gemini) are **disabled by default** until credentials are supplied and explicitly selected—preventing accidental transmission of private documents to third-party APIs.
