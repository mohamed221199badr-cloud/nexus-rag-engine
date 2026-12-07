# Nexus — Technology Matrix (provisional) + Roadmap

## Matrix: compare before you lock. "Best for learning" ≠ "best at scale".

### 1. Vector store
| Option | How it works | Pros | Cons | When to use / avoid |
|---|---|---|---|---|
| **Postgres + pgvector (v1 pick)** | Vectors as a column type, HNSW/IVFFlat index, SQL + JSONB in one DB | One store, ACID, transactions, filtering, free, you already know Postgres | ANN at 10M+ vectors slower than dedicated DBs; index build is heavy; dimension fixed per table | Default for v1–medium scale. Avoid if you need managed scale or millisecond ANN at 100M+. |
| Qdrant | Dedicated vector DB, HNSW, payload filtering, Rust | Fast ANN, great filtering, good docs, cloud/local | Second DB to operate/backup; another failure mode | Second provider to prove the port; pick as primary if vectors dominate the workload. |
| Weaviate / Milvus | Dedicated, Weaviate = GraphQL+modules, Milvus = distributed | Rich features / horizontal scale | Heavier ops, more concepts to learn | Only if requirements demand them; not for v1. |
| SQLite + sqlite-vec / Chroma / FAISS | Embedded / file-based | Zero ops, great for tests/demos | No concurrency, no multi-user, no durability story | Tests, local demos, SDK embedded mode — never as the service store. |

Decision rule: store model+dimension with every vector; changing dimension = new collection + re-index. Never migrate vectors in place silently.

### 2. LLM + embeddings (behind one port each — never one object doing both)
| Option | Pros | Cons |
|---|---|---|
| OpenAI-compatible API (OpenAI / Ollama / vLLM) | Best quality/cost range, `base_url` swap is trivial, streaming + structured output | Paid (OpenAI), rate limits, data leaves your machine |
| Cohere (embed multilingual) | Strong multilingual embeddings, rerank API | Paid, second vendor, API drift |
| Local: sentence-transformers / Ollama embeddings | Free, private, reproducible, no key | Quality + GPU/CPU cost, you own serving |
| Anthropic / Gemini / Mistral (generation only) | Quality alternatives | Same paid/API trade-off; keep behind the port |

v1: local embeddings for tests + one hosted provider for quality comparison. Measure cost/latency per query from day one.

### 3. API framework
FastAPI (pick): async, Pydantic v2 validation, OpenAPI, DI — fits typed Python + async DB.
Flask: simpler, sync, less boilerplate — fine for a tiny demo, weaker for async + validation.
Django/DRF: batteries included (admin/auth/ORM) — heavier, slower to learn for this scope.
Litestar: modern alternative — smaller ecosystem. Revisit only if FastAPI blocks you.

### 4. Background jobs
None first (direct async / BackgroundTasks) → Celery + RabbitMQ + Redis when you have a real
long job needing retry/persistence/visibility. Alternatives: ARQ / Dramatiq (simpler, Redis-only),
Temporal (durable workflows, heavy). mini-rag pays RabbitMQ+Redis+Flower from day one — we earn it.

### 5. Parsing / chunking
Start hand-rolled deterministic chunker (chars → tokens, overlap honoured, metadata preserved)
so you *understand* boundaries. Then compare: LangChain splitters (fast, opaque defaults),
unstructured / Docling (layout, tables — heavy), PyMuPDF + python-docx + openpyxl (explicit,
per-type loaders — v1 pick). Tables: keep as Markdown + row metadata, never flatten silently.

### 6. Retrieval
Dense (v1) → + BM25 (Postgres `tsvector` or `rank_bm25`) → hybrid (RRF) → reranker
(Cohere Rerank / cross-encoder local). Measure recall@k on your golden set at each step;
do not add a technique because it sounds advanced. Query rewriting/decomposition only after
you can show a failing query it fixes.

### 7. Eval / observability
Golden set (50–100 Q/A + expected sources, curated by you) + recall@k, faithfulness (claim→source),
abstention rate, latency p50/p95, cost/query. RAGAS / DeepEval: useful, but LLM-as-judge is
noisy — always pair with human spot-checks. Logs: structlog + correlation id; traces: OpenTelemetry
later, not day one.

## Roadmap (milestones, each ends with tests + ADR + demo + interview Q&A)

- **M0 — Audit + foundations (this week):** PRD skeleton, ADR-000 (stack, provisional),
  ADR-001 (pgvector first), repo `nexus/` skeleton, `uv` + lockfile, CI (lint+test), golden-set format.
- **M1 — Core ports + chunker:** `Chunker` protocol + deterministic impl, unit tests
  (overlap, boundaries, metadata, empty/Unicode), benchmark vs LangChain splitter.
- **M2 — Ingestion:** validation (magic bytes), PDF/DOCX/TXT loaders, dedup by hash, versioning,
  Asset/Document tables + Alembic, error taxonomy.
- **M3 — Indexing:** Embedder port, pgvector adapter, batch embed, dimension guard, re-index plan.
- **M4 — Retrieval:** dense top-k + filter, BM25, hybrid RRF, reranker — each measured on golden set.
- **M5 — Generation:** prompt builder, citations, abstention, structured output, conversation context.
- **M6 — API + SDK:** FastAPI routes, auth (API key → JWT later), DI, errors, versioning, Python SDK.
- **M7 — Workers + Docker:** Celery only if needed, Compose (Postgres+API+worker), health/readiness.
- **M8 — Eval + observability:** eval harness, regression tests, dashboards, cost/latency tracking.
- **M9 — Three demo apps:** sales KB, docs assistant, research assistant — same engine, no core changes.
- **M10 — Hardening:** multi-tenancy/ACL, rate limiting, backup/restore, deployment guide, threat model.

## Overengineering watchlist
13-service Compose on day one; a factory for every class; LangGraph agents before retrieval works;
microservices before one service is slow; Kubernetes before Docker Compose works; a custom
vector DB; adding a tool because it looks good on a CV. If you cannot name the failure it
prevents or the measurement it improves, do not add it.
