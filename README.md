# Nexus RAG Engine

> محرك RAG عام، قابل لإعادة الاستخدام — مبني من الصفر للتعلم.

## ما هذا؟
- مكتبة Python + خدمة API (قريبًا) + SDK.
- لا يعتمد على مجال معين: مبيعات، دعم، أبحاث — نفس المحرك.

## البداية السريعة
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pytest
python -m pytest -v
```

## ما تم حتى الآن

### الخطوة 1 — التقطيع
- `nexus/domain.py`: `Document` و `Chunk` (بيانات فقط).
- `nexus/chunking.py`: `Chunker` (عقد) + `SimpleChunker` (تقسيم بالحروف مع overlap).
- `tests/test_chunking.py`: 5 اختبارات — كلها ناجحة.

### الخطوة 2 — الـ ingestion
- `nexus/loaders.py`: `Loader` (عقد) + `TxtLoader` (قراءة `.txt` بـ UTF-8).
- `nexus/ingestion.py`: `ingest_file()` — ملف ← `Document` ← chunks.
- 9 اختبارات — كلها ناجحة.

### الخطوة 3 — التضمين والتخزين والبحث
- `nexus/embeddings.py`: `Embedder` (عقد) + `HashEmbedder` (تضمين حتمي للتعلم والاختبار، مش نموذج حقيقي).
- `nexus/vector_store.py`: `VectorStore` (عقد) + `InMemoryVectorStore` (بحث بـ cosine similarity).
- `nexus/retrieval.py`: `index_chunks()` و `retrieve()` — ربط السؤال بالمخزن.
- `nexus/domain.py`: `RetrievedChunk` (chunk + score).
- 21 اختبارًا — كلها ناجحة.

## القرارات
- من الصفر، بدون clone.
- `venv + pip` الآن، و `uv` لاحقًا بقرار مسجل.
- التقسيم بالحروف أولًا للتعلم، ثم tokens.
- كل chunk يحمل مصدره، لعمل citation لاحقًا.
