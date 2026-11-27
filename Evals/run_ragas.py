
import json
import asyncio
from pathlib import Path

from Evals.metrics.rag_metrics import RAG_METRICS


BASE_DIR = Path(__file__).resolve().parent

INPUT_PATH = BASE_DIR / "datasets" / "rag_evaluation_results.json"
OUTPUT_PATH = BASE_DIR / "datasets" / "ragas_scores.json"


async def run_evaluation():

    # 1. Load evaluation data
    with open(INPUT_PATH, "r", encoding="utf-8") as file:
        data = json.load(file)

    print(f"Loaded {len(data)} evaluation test cases.")

    results = []

    # 2. Evaluate each test case
    for index, test_case in enumerate(data, start=1):

        print(f"\nEvaluating test case {index}/{len(data)}")

        question = test_case["user_input"]
        answer = test_case["response"]
        contexts = test_case["retrieved_contexts"]
        reference = test_case["reference"]

        scores = {}

        # 3. Run each metric
        for metric_name, metric in RAG_METRICS.items():

            if metric_name == "faithfulness":
                result = await metric.ascore(
                    user_input=question,
                    response=answer,
                    retrieved_contexts=contexts
                )

            elif metric_name == "answer_relevancy":
                result = await metric.ascore(
                    user_input=question,
                    response=answer
                )

            elif metric_name == "context_precision":
                result = await metric.ascore(
                    user_input=question,
                    reference=reference,
                    retrieved_contexts=contexts
                )

            elif metric_name == "context_recall":
                result = await metric.ascore(
                    user_input=question,
                    retrieved_contexts=contexts,
                    reference=reference
                )

            elif metric_name == "factual_correctness":
                result = await metric.ascore(
                    response=answer,
                    reference=reference
                )

            scores[metric_name] = result.value

            print(f"{metric_name}: {result.value}")

        # 4. Store test case scores
        results.append({
            "user_input": question,
            "scores": scores
        })

    # 5. Save scores
    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    print("\n========== RAGAS EVALUATION COMPLETED ==========")

    # 6. Calculate average score for each metric
    metric_names = list(RAG_METRICS.keys())

    for metric_name in metric_names:

        values = [
            item["scores"][metric_name]
            for item in results
        ]

        average = sum(values) / len(values)

        print(f"{metric_name}: {average:.4f}")

    print("\nScores saved to:", OUTPUT_PATH)


if __name__ == "__main__":
    asyncio.run(run_evaluation())
