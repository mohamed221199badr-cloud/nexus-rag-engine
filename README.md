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

## ما تم حتى الآن — الخطوة 1
- `nexus/domain.py`: `Document` و `Chunk` (بيانات فقط).
- `nexus/chunking.py`: `Chunker` (عقد) + `SimpleChunker` (تقسيم بالحروف مع overlap).
- `tests/test_chunking.py`: 5 اختبارات — كلها ناجحة.

## القرارات
- من الصفر، بدون clone.
- `venv + pip` الآن، و `uv` لاحقًا بقرار مسجل.
- التقسيم بالحروف أولًا للتعلم، ثم tokens.
- كل chunk يحمل مصدره، لعمل citation لاحقًا.
