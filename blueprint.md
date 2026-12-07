# Nexus RAG Engine — Project Blueprint (v0.1, 7 Dec 2026)

Owner: Mohamed Badr. Mentor: souly (Senior AI Engineer / Architect / Reviewer).
Rule: **Mohamed writes the code. souly explains, compares, reviews, challenges.**

## 1. What we're building
Domain-agnostic, modular, reusable RAG infrastructure — not a sales app, not a support app.
One core engine, usable two ways:
- **Library:** `import nexus` in a Python app / agent (same process).
- **Service:** FastAPI service + Python SDK over HTTP (separate process).

Future integrations (proof, not scope now): sales agent, support agent, research assistant,
enterprise KM, technical support. The core must not know about poultry, tickets, or papers.

## 2. Non-goals for v1
No microservices, no multi-agent orchestration, no paid service, no custom vector DB,
no LangChain/LangGraph as the core abstraction (use libraries only where they earn it).
No production claim until: tests + eval + auth/isolation + reproducible deploy exist.

## 3. Initial architecture (modular monolith)

```
nexus/                  # pure core, no FastAPI / no Celery / no DB driver imports
  domain/               # Document, Chunk, RetrievedChunk, Answer, Citation — dataclasses
  ports/                # Protocols (interfaces): Loader, Chunker, Embedder,
                        #   VectorStore, Retriever, Reranker, Generator
  ingestion/            # validate -> parse -> chunk -> dedup/version -> embed -> index
  retrieval/            # dense + (later) BM25/hybrid, filter, rerank, select context
  generation/           # prompt build, grounded answer, citations, abstain
  evaluation/           # golden set, recall@k, faithfulness, latency/cost
adapters/               # one file per provider: pgvector, qdrant, openai, cohere,
                        #   local embeddings, pypdf, docx, etc. — swappable via ports
api/                    # FastAPI thin layer: validation, auth, DI, errors — no RAG logic
sdk/                    # thin client over the API, same method names as core
workers/                # background jobs (ingestion/indexing) — only when sync is too slow
infra/                  # Docker Compose (Postgres+pgvector first), Alembic, observability
```

Key rules:
- Core depends on **ports, not providers** (Dependency Inversion). Providers depend on core.
- One project/collection = one tenant boundary. Every query filters by it; no cross-tenant leak.
- Every chunk carries: `document_id, content_hash, chunk_index, source (file/page/offset),
  embedding_model + dimension, created_at`. No chunk without provenance = no citation.
- Config via `pydantic-settings`, typed, validated at startup, fail fast. No duplicated keys.
- Sync LLM/embedding calls never run inside an async request handler without `to_thread`.

## 4. Data flow (v1, happy path)
Upload -> validate (type/size/magic bytes, not only MIME) -> store raw + Asset row
-> parse (per-type loader) -> chunk (deterministic, overlap honoured, metadata preserved)
-> dedup by content_hash -> embed in batches -> insert (metadata + vectors in one tx)
-> query -> embed query -> retrieve top-k (+ filter) -> rerank/select -> build prompt
with citations -> generate -> return answer + citations + scores, never just text.

## 5. Technology evaluation — provisional, not locked
See `docs/tech-matrix.md` for the full matrix. Headline recommendations to test in Stage A:
- **Vector store v1: PostgreSQL + pgvector.** One store for metadata + vectors, ACID,
  JSONB filtering, free, already in mini-rag. Qdrant stays as the second provider to prove
  the port works. Revisit if: >10M vectors, heavy filtered ANN, or dedicated ops team.
- **API: FastAPI.** Async, Pydantic v2, OpenAPI free. Flask/Django are valid; FastAPI wins
  here for typed DI + async + docs, not popularity.
- **Queue v1: none, then Celery/RabbitMQ+Redis only if ingestion proves slow.**
  Start with FastAPI BackgroundTasks / direct async; add Celery when a real job needs
  retry, persistence, and Flower. mini-rag starts with 13 containers — we start with 2.
- **Embeddings/LLM: provider behind a port.** Start local + OpenAI-compatible for learning,
  keep Cohere/OpenAI adapters. Never hard-code a model id in core; store model+dimension
  with every vector (dimension change = new collection / re-index, by design).
- **Parsing/chunking: no framework magic first.** Hand-rolled deterministic chunker
  (tested) before LangChain splitters, so you understand boundaries, overlap, and metadata loss.
- **Eval: RAGAS-style metrics implemented small + LLM-as-judge with known limits,**
  plus a golden set you curate. No eval = no claim about quality.

## 6. Requirements (summary)
Functional: ingest PDF/DOCX/TXT/XLSX, validate/dedup/version, chunk, embed, dense retrieval,
metadata filter, grounded answer with citations + abstention, project isolation, async jobs,
SDK + REST, golden-set eval.
Non-functional: free/open-source only, reproducible (uv/pip + lockfile + Docker),
typed + tested, structured logs/traces, latency/cost tracked, secrets never in repo,
one branch per milestone, full test suite before any report.

## 7. Milestones (see roadmap.md)
M0 Audit + PRD/ADRs (now) → M1 Core ports + deterministic chunker + tests → M2 Ingestion
(PDF/DOCX, dedup/version) → M3 pgvector indexing → M4 Retrieval (dense, then hybrid/BM25,
rerank, measured) → M5 Grounded generation (citations/abstain) → M6 API + auth + SDK
→ M7 Workers + Docker → M8 Eval + observability → M9 Three demo apps → M10 Hardening/deploy.
Each milestone ends with: tests passing, ADR updated, demo, interview Q&A, checkpoint in your words.

## 8. What mini-rag gives us / what we do NOT copy
Keep: the *idea* of LLMFactory + VectorDBFactory, the project/asset/chunk tables,
the upload→process→index→search→answer route shape, pgvector + Alembic.
Adapt/replace: factories become registries with validation, chunker rewritten,
RetrievedDocument gains source/score/id, sync clients made async-safe, auth + tests added.
Drop for v1: Mongo/motor legacy, Flower/Grafana/Prometheus stack, Qdrant-as-default,
13-service Compose. License: Apache-2.0 — keep attribution, keep upstream separate
in `upstream-mini-rag/` (read-only), never mix its code into `nexus/` without an ADR.
