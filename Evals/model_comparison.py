
import json
from pathlib import Path

from database import SessionLocal
from hybrid_retrieval_service import hybrid_search
from ai_service import generate_ai_response


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "datasets" / "rag_test_dataset.json"
RESULT_PATH = BASE_DIR / "datasets" / "model_comparison_results.json"

MODELS = [
    "qwen2.5:1.5b",
    "qwen2.5:3b",
    "qwen2.5:7b",
]

# Keywords required to consider an answer correct.
# Each test case has its own keyword list.
EXPECTED_KEYWORDS = {
    "Where does Lala Company have its offices?": [
        "bengaluru",
        "mysuru",
        "hyderabad",
        "pune",
    ],
    "What type of company is Orbitex Global?": [
        "logistics",
        "supply chain",
    ],
    "What is Lala Company's annual revenue?": [
        "not available",
    ],
    "What are the standard working hours, and can employees work flexible hours?": [
        "9",
        "6",
        "manager approval",
    ],
    "How many annual, sick, and casual leave days do employees receive?": [
        "18",
        "12",
        "10",
    ],
    "Which regions does Orbitex Global operate across?": [
        "asia",
        "europe",
        "north america",
    ],
}


def evaluate_answer(answer, expected_keywords):

    answer_lower = answer.lower()

    matched_keywords = [
        keyword
        for keyword in expected_keywords
        if keyword.lower() in answer_lower
    ]

    missing_keywords = [
        keyword
        for keyword in expected_keywords
        if keyword.lower() not in answer_lower
    ]

    score = len(matched_keywords) / len(expected_keywords)

    is_correct = score == 1.0

    return {
        "score": score,
        "is_correct": is_correct,
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
    }


def run_model_comparison():

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        test_cases = json.load(file)

    db = SessionLocal()
    results = []

    try:
        for index, test_case in enumerate(test_cases, start=1):

            question = test_case["question"]
            expected_document_id = test_case["document_id"]

            print(f"\n{'=' * 60}")
            print(f"TEST CASE {index}: {question}")
            print(f"Expected document ID: {expected_document_id}")

            # Retrieve context only once per question
            chunks = hybrid_search(
                question=question,
                db=db,
                top_k=3
            )

            retrieved_contexts = [
                chunk["content"] for chunk in chunks
            ]

            retrieved_document_ids = list(dict.fromkeys(
                chunk["document_id"] for chunk in chunks
            ))

            context = "\n\n".join(retrieved_contexts)

            model_answers = {}

            # Use exactly the same context for all models
            for model_name in MODELS:

                print(f"\nTesting model: {model_name}")

                if context:
                    answer = generate_ai_response(
                        user_message=question,
                        context=context,
                        model=model_name
                    )
                else:
                    answer = (
                        "I couldn't find relevant information "
                        "in the uploaded company documents."
                    )

                model_answers[model_name] = answer

                print("Answer:", answer)

            results.append({
                "question": question,
                "reference": test_case["ground_truth"],
                "expected_keywords": EXPECTED_KEYWORDS.get(question, []),
                "expected_document_id": expected_document_id,
                "retrieved_document_ids": retrieved_document_ids,
                "source_match": expected_document_id in retrieved_document_ids,
                "retrieved_contexts": retrieved_contexts,
                "model_answers": model_answers
            })

    finally:
        db.close()

    # Save comparison results
    with open(RESULT_PATH, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    print("\nMODEL COMPARISON COMPLETED!")
    print("Results saved to:", RESULT_PATH)

    # Model comparison summary
    results = json.loads(RESULT_PATH.read_text(encoding="utf-8"))

    print("\n" + "=" * 60)
    print("MODEL COMPARISON SUMMARY")
    print("=" * 60)

    for model in MODELS:

        correct = 0
        total = len(results)

        total_score = 0

        for item in results:

            answer = item["model_answers"][model]

            expected_keywords = item["expected_keywords"]

            evaluation = evaluate_answer(
                answer,
                expected_keywords
            )

            total_score += evaluation["score"]

            if evaluation["is_correct"]:
                correct += 1

            print(f"\nQuestion: {item['question']}")
            print(f"Model: {model}")
            print(f"Keyword score: {evaluation['score']:.2f}")
            print(f"Matched: {evaluation['matched_keywords']}")
            print(f"Missing: {evaluation['missing_keywords']}")

        accuracy = (correct / total) * 100
        average_keyword_score = (total_score / total) * 100

        print("\n" + "-" * 60)
        print(f"Model: {model}")
        print(f"Fully correct answers: {correct}/{total}")
        print(f"Full correctness rate: {accuracy:.2f}%")
        print(f"Average keyword score: {average_keyword_score:.2f}%")
        print("-" * 60)


if __name__ == "__main__":
    run_model_comparison()
