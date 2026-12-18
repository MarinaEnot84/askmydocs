# Qdrant

Qdrant — векторная база данных, которая хранит эмбеддинги и метаданные.

## Коллекции и точки
Коллекция в Qdrant — аналог таблицы. В AskMyDocs используется коллекция с именем `docs`.
Каждая точка (point) состоит из векторного представления и payload (метаданных).
Размер dense-вектора — 384 измерения, метрика сходства — Cosine.

## Payload и payload-индексы
Payload — это JSON-объект с метаданными точки: source (путь к файлу), chunk (номер чанка), tenant_id, text (сам текст чанка).
Для быстрой фильтрации по payload-полям в Qdrant создаются payload-индексы.
В AskMyDocs проиндексированы поля source (keyword), chunk (integer) и tenant_id (keyword с параметром is_tenant).

## HNSW
Qdrant использует HNSW (Hierarchical Navigable Small World) — графовый индекс для approximate nearest neighbor поиска.
Параметр m по умолчанию — 16, ef_construct — 100.
Поиск по графу приближённый, но быстрый: на миллионах векторов recall обычно 90–99%.

## Квантизация
Для экономии памяти в Qdrant применяется scalar quantization (тип INT8).
Quantile — 0.99, always_ram — true. Сжатие INT8 уменьшает размер векторов в 4 раза с потерей recall около 1%.
Квантизация задаётся при создании коллекции в параметре quantization_config.

## gRPC и REST
Qdrant доступен по двум протоколам: REST на порту 6333 и gRPC на порту 6334.
В AskMyDocs включён gRPC (QDRANT_PREFER_GRPC=true) — он быстрее REST на батчах и больших payload.

## Hybrid search
Hybrid search объединяет два типа векторов: dense (MiniLM, 384 измерения) и sparse (BM25 через fastembed).
Объединение результатов делается через RRF (Reciprocal Rank Fusion) — метрика работает с рангами, а не с абсолютными скорами.
Для каждого бранча создаётся Prefetch, затем вызывается FusionQuery с Fusion.RRF.

## Мультитенантность
Мультитенантность в Qdrant обеспечивается полем tenant_id в payload.
Payload-индекс для tenant_id создаётся с параметром is_tenant=true — это оптимизация под мультитенантность.
Фильтр по tenant_id применяется в каждом запросе: и в Prefetch, и на верхнем уровне query_points.