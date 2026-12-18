# AskMyDocs — RAG-чат по документации на Qdrant

## Что делает
- Индексирует `.md/.txt/.py` в Qdrant (dense + sparse, named vectors)
- Hybrid search: dense (MiniLM) + sparse (BM25) через RRF fusion
- Multi-tenancy: `tenant_id` в payload + обязательный фильтр в каждом запросе
- Quantization: scalar INT8 / binary (конфигурируется при создании коллекции)
- Отвечает на вопросы только по найденному контексту, со ссылками [1], [2]
- Стримит ответ в UI (SSE)
- Eval на golden set (recall@k + latency) — с pandas/NumPy отчётом

## Архитектура
[ingest] → chunking → dense (MiniLM) + sparse (BM25) → Qdrant (named vectors, COSINE, HNSW, payload-индексы, quantization)
[query] → embed dense+sparse → prefetch dense + prefetch sparse → RRF fusion → top-k → prompt → LLM (stream) → SSE → React

## Быстрый старт
### 1. Qdrant
docker compose up -d

### 2. Backend
cp backend/.env.example backend/.env
cd backend && pip install -r requirements.txt
uvicorn app.main:app --reload
curl -X POST "http://localhost:8000/api/ingest?dir_path=docs&tenant_id=default"

### 3. Frontend
cd frontend && npm install && npm run dev

## Результаты eval

Golden set: 20 вопросов. Корпус: 17 чанков в Qdrant (docs/ — 5 файлов).

| Mode | recall@1 | recall@3 | recall@5 | latency median | latency p95 |
|---|---|---|---|---|---|
| dense-only | 0.50 | 0.70 | 0.70 | 123.6 ms | 172.2 ms |
| hybrid (dense+sparse, RRF) | 0.80 | 1.00 | 1.00 | 113.9 ms | 143.3 ms |

Hybrid retrieval (dense MiniLM + sparse BM25, RRF fusion) поднимает recall@5
с 70% до 100% и recall@1 с 50% до 80% при сопоставимой latency.
Sparse BM25 ловит точные термины (порты, аббревиатуры, имена полей),
которые dense-эмбеддинги пропускают.

Воспроизвести: `cd backend && python -m eval.evaluate`

## Ключевые решения
- Hybrid search: dense + sparse через RRF. Prefetch limit = 4× top_k, чтобы fusion не «съел» хорошие результаты.
- Filterable HNSW: payload-фильтры (tenant_id, source) применяются во время обхода графа.
- Multi-tenancy: `tenant_id` в payload + `is_tenant=True` на payload-индексе; фильтр на каждом Prefetch и на верхнем уровне `query_points`.
- Idempotent ingest: `delete(FilterSelector по source+tenant)` перед `upsert`, id = `uuid5(tenant:source:chunk)`.
- Quantization: scalar INT8 (`quantile=0.99, always_ram=True`) → ~4× меньше памяти, ~1% recall loss (замеряется `compare_quantization.py`).
- NumPy: dtype float32 для эмбеддингов, `np.median/percentile` для latency, `np.mean` для recall.
- pandas: только в eval-отчётах (`to_markdown`, `to_csv`), не в hot path.

## Ограничения
- Нет reranking (cross-encoder)
- Binary quantization без rescoring теряет recall сильнее — нужен `oversampling` + rescore
- Нет LLM-as-judge для faithfulness