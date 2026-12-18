# Метрики оценки

## recall@k
recall@k — доля релевантных документов, найденных среди первых k результатов.
В AskMyDocs recall@k считается на golden set: для каждого вопроса проверяется, содержит ли один из top-k чанков подстроку expected_substring.
Recall@1, recall@3, recall@5 считаются отдельно. Чем больше k, тем выше recall.
Главная метрика retrieval — recall@5.

## faithfulness
faithfulness — насколько ответ LLM опирается на контекст, а не на общие знания модели.
В AskMyDocs реализована claim-based faithfulness: LLM-судья разбивает ответ на атомарные утверждения (claims) и проверяет каждое на опору в контексте.
Score = число подтверждённых claims / общее число claims.

## Answer relevance
Answer relevance — отвечает ли ответ на заданный вопрос.
RAGAS-подход: LLM генерирует N гипотетических вопросов, на которые отвечает данный ответ, потом считается cosine similarity между оригинальным вопросом и каждым сгенерированным.
Итоговый score — среднее cosine similarity.

## Context precision
Context precision@k — ранг-зависимая метрика: штрафует за релевантные документы на низких позициях.
Формула: для каждого релевантного документа на позиции i считается precision@i, затем среднее.

## LLM-as-judge
LLM-as-judge — использование другой LLM для оценки качества ответов.
В AskMyDocs судья вызывается через with_structured_output с Pydantic-схемой FaithfulnessResult, temperature=0 для детерминизма.