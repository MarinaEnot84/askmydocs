# FAQ и troubleshooting

## Порт FastAPI по умолчанию
FastAPI запускается через uvicorn на порту 8000. Адрес — http://localhost:8000.
Swagger UI доступен на http://localhost:8000/docs.

## Порт Qdrant REST
Qdrant REST работает на порту 6333. Health-check — curl http://localhost:6333/healthz.

## Порт Qdrant gRPC
Qdrant gRPC работает на порту 6334. Если gRPC не поднят, ошибка: Connection refused.

## Ошибка "Collection docs doesn't exist"
Если коллекция не найдена, значит ingest не запускался или завершился с 0 чанков.
Проверьте, что dir_path указывает на папку с документами. Если uvicorn запущен из backend/, относительный путь docs не найдётся — используйте абсолютный путь.

## Ошибка "chunks: 0"
Ingest вернул 0 чанков — значит, файлы не найдены.
Проверьте путь dir_path, расширения (.md, .txt, .py) и права доступа.

## Где хранится история eval прогонов
В проекте langgraph-agent-harness история eval-прогонов хранится в SQLite — файл eval_runs.db.
Таблицы: eval_runs (агрегаты по прогонам) и eval_cases (по каждому примеру).
В продакшене SQLite заменяется на PostgreSQL.

## LangSmith
LangSmith — платформа для трейсинга LLM-приложений.
Включается через переменные LANGCHAIN_TRACING_V2=true и LANGCHAIN_API_KEY.
Если LANGCHAIN_TRACING_V2=false, трейсы не отправляются.