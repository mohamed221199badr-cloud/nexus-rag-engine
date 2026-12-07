# mini-rag Audit — Evidence (7 Dec 2026)

Repo: https://github.com/bakrianoo/mini-rag
Checked: default branch `tut-017`, HEAD `77050419ad3dd749702fdbea71e6181e376afcd3`,
86 commits, 776 stars, 353 forks, created 2024-02-27. License: **Apache-2.0** — reusable
with attribution; keep LICENSE, keep upstream in a separate read-only folder.

## Layout (src/ only, ~70 files, no tests/, no pyproject.toml)
- `src/main.py` — FastAPI app, deprecated `app.on_event("startup")`, builds engine +
  LLM + embedding + vector clients and stores them on `app.*`.
- `src/helpers/config.py` — `pydantic-settings` Settings. Bugs: `OPENAI_API_KEY` declared
  twice, typos `DAFAULT` (INPUT/GENERATION), `FILE_DEFAULT_CHUNK_SIZE=512000` is actually
  the upload read size, not a chunk size. No validation of literals at runtime.
- `src/requirements.txt` — pinned, old: fastapi 0.110.2, langchain 0.1.20, openai 1.75.0,
  cohere 5.5.8, qdrant-client 1.10.1, SQLAlchemy 2.0.36, pgvector 0.4.0, celery 5.5.3,
  motor 3.4.0 + pydantic-mongo (legacy Mongo path, still installed). Requires Python 3.10;
  this machine is Python 3.12.3 — expect drift, do not upgrade blindly.
- `docker/docker-compose.yml` — 13 services: fastapi, celery-worker, celery-beat, flower,
  nginx, pgvector (pg17), qdrant, prometheus, grafana, node-exporter, postgres-exporter,
  rabbitmq, redis. Heavy for a tutorial; most of it is not needed to learn RAG.

## Pipelines traced (from source, not README)
**Ingest:** `POST /api/v1/data/upload/{project_id}` (`routes/data.py`) → `DataController.validate_uploaded_file`
(checks `file.content_type` against allow-list + `file.size` — both client-controlled/unreliable)
→ `aiofiles` write to `assets/files/<project_id>/<random>_<cleaned name>` → `Asset` row (Postgres).
`POST /api/v1/data/process/{project_id}` → Celery `process_project_files` → `ProcessController`:
only `.txt` (TextLoader) and `.pdf` (PyMuPDFLoader); no DOCX/XLSX. `process_simpler_splitter`:
joins all pages with `" "`, splits on `"\n"`, accumulates chars until `len >= chunk_size`
(default 100 in code, overlap param accepted and **ignored**), **discards all metadata**
(`metadata={}`), drops page numbers/offsets. Chunks → `DataChunk` rows.

**Index:** `POST /api/v1/nlp/index/push/{project_id}` → Celery `index_data_content` (paginates
chunks, retries 3x) → `NLPController.index_into_vector_db`: `embed_text(texts, DOCUMENT)` in one
batch → `create_collection` → `insert_many(batch_size=50)`.
Collection name: `collection_<embedding_size>_<project_id>`. pgvector creates one table per
project: `text, vector(dim), metadata jsonb, chunk_id FK → chunks(chunk_id)`, HNSW index only
after 100 rows (`VECTOR_DB_PGVEC_INDEX_THRESHOLD`).

**Query/answer:** `POST /api/v1/nlp/index/search|answer/{project_id}` → embed query
(`DocumentType.QUERY`) → `search_by_vector` top-k cosine (`1 - vector <=> :vector` in pgvector;
Qdrant equivalent) → `RetrievedDocument{text, score}` — **no chunk_id, no source, no page**.
`answer_rag_question`: system prompt + numbered doc prompts + footer from `TemplateParser`
(en/ar) → `generation_client.generate_text(prompt, chat_history)` (sync OpenAI client,
`chat_history.append(...)` mutates the caller's list) → returns `answer, full_prompt, chat_history`
(full prompt is returned to the API caller — prompt leakage).

## Abstractions — the good idea, the weak execution
- `LLMInterface` (5 methods, all sync): `set_generation_model`, `set_embedding_model`,
  `generate_text`, `embed_text`, `construct_prompt`. No async, no streaming, no structured
  output, no token/cost accounting. One object does generation **and** embedding.
- `VectorDBInterface` (10 methods): connect/disconnect, collection CRUD, insert_one/many,
  `search_by_vector` only. No filter, no delete-by-id, no hybrid, no rerank hook.
- `LLMProviderFactory` / `VectorDBProviderFactory`: `if provider == ...: return X`, else
  `return None` (silent failure, no error, no registry, no validation). Providers: OpenAI +
  Cohere (LLM), Qdrant + PGVector (vector DB). OpenAI provider uses `base_url` so it can
  point at Ollama-compatible servers — useful.
- `models/db_schemes/minirag/schemes/`: `projects` (id, uuid, timestamps — no name, no
  owner/tenant), `assets`, `chunks` (text, JSONB metadata, order, project_id, asset_id),
  `celery_task_executions`. No content hash, no document version, no embedding-model/version
  column, no dedup key.

## What is missing (gaps that define Nexus scope)
1. **No tests at all.** No `tests/`, no pytest config. Nothing proves retrieval or chunking works.
2. **No auth / authorisation / tenancy.** `get_project_or_create_one(project_id)` auto-creates
   any integer project; any caller can read any project. No API key, no user, no ACL.
3. **No evaluation.** No golden set, no recall/precision/faithfulness, no latency/cost tracking
   (Prometheus counts requests, not RAG quality).
4. **No hybrid retrieval.** Dense only. No BM25, no metadata filter in search, no reranker.
5. **No grounding guarantees.** No citations (no source in result), no abstention, no
   hallucination check; `process_text` just truncates context to 1024 chars.
6. **No dedup/versioning/incremental update.** Re-upload = duplicate chunks; `do_reset`
   drops the whole collection. No content hash, no updated-file handling.
7. **Correctness risks:** sync OpenAI calls inside async code (blocks event loop); `LIMIT {limit}`
   interpolated into SQL (limit is validated by Pydantic, but pattern is unsafe); collection
   name interpolated into DDL (`f"CREATE TABLE {collection_name}"` — project_id is int, so
   low risk today, brittle if that changes); `file.size` may be 0/None with some clients.

## Verdict
Use as a **reference architecture and a negative-example catalogue**, not a codebase to fork
and extend blindly. Keep: factory idea, route shape, pgvector+Alembic, project/asset/chunk
tables. Rebuild: chunker, retrieval result, factories (registry + errors), config, tests,
auth, eval. Start Nexus as a clean `nexus/` package; keep this repo read-only under
`upstream-mini-rag/` and record every reuse in an ADR.
