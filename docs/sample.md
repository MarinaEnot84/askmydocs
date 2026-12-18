# AskMyDocs — пример документации

## Запуск backend
Для запуска backend выполните:
    uvicorn app.main:app --reload
Сервер будет доступен на http://localhost:8000.

## Где хранятся эмбеддинги
Эмбеддинги хранятся в Qdrant. Коллекция называется `docs`.
Для мультитенантности в payload каждой точки есть поле `tenant_id`.

## Модель эмбеддингов
Для dense-эмбеддингов используется MiniLM (sentence-transformers/all-MiniLM-L6-v2).
Для sparse — BM25 через fastembed (Qdrant/bm25).

## Hybrid search
Hybrid search объединяет dense и sparse через RRF (Reciprocal Rank Fusion).
Это повышает recall на запросах с точными терминами.