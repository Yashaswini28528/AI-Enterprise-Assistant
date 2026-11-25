
from ragas.metrics.collections import (
    Faithfulness,
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
    FactualCorrectness
)

from Evals.ragas_config import (
    evaluator_llm,
    evaluator_embeddings
)


# 1. Checks whether answers are supported by retrieved context
faithfulness = Faithfulness(
    llm=evaluator_llm
)


# 2. Checks whether answers are relevant to user questions
answer_relevancy = AnswerRelevancy(
    llm=evaluator_llm,
    embeddings=evaluator_embeddings
)


# 3. Checks the relevance of retrieved document chunks
context_precision = ContextPrecision(
    llm=evaluator_llm
)


# 4. Checks whether retrieved context covers the reference answer
context_recall = ContextRecall(
    llm=evaluator_llm
)


# 5. Checks factual correctness against the reference answer
factual_correctness = FactualCorrectness(
    llm=evaluator_llm
)


# Central collection of evaluation metrics
RAG_METRICS = {
    "faithfulness": faithfulness,
    "answer_relevancy": answer_relevancy,
    "context_precision": context_precision,
    "context_recall": context_recall,
    "factual_correctness": factual_correctness
}
