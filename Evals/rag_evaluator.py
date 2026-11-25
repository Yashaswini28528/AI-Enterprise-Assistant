
import json
from pathlib import Path

from database import SessionLocal
from hybrid_retrieval_service import hybrid_search
from ai_service import generate_ai_response


# Dataset and output file paths
BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "datasets" / "rag_test_dataset.json"
RESULT_PATH = BASE_DIR / "datasets" / "rag_evaluation_results.json"


def run_rag_evaluation():

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        test_cases = json.load(file)

    db = SessionLocal()

    results = []

    try:
        for index, test_case in enumerate(test_cases, start=1):

            question = test_case["question"]
            document_id = test_case["document_id"]

            print(f"\nRunning test case {index}: {question}")
            print("Target document ID:", document_id)

            # Retrieve chunks only from the expected document
            chunks = hybrid_search(
                question=question,
                db=db,
                top_k=8,
                document_id=document_id
            )

            # Prepare retrieved context
            retrieved_contexts = [
                chunk["content"] for chunk in chunks
            ]

            # Generate chatbot response
            if chunks:
                context = "\n\n".join(retrieved_contexts)

                answer = generate_ai_response(
                    user_message=question,
                    context=context
                )
            else:
                answer = (
                    "I couldn't find relevant information "
                    "in the uploaded company documents."
                )

            # Prepare data for Ragas
            results.append({
                "user_input": question,
                "response": answer,
                "retrieved_contexts": retrieved_contexts,
                "reference": test_case["ground_truth"]
            })

            print("Retrieved chunks:", len(chunks))
            print("Generated answer:", answer)

    finally:
        db.close()

    # Save evaluation results
    with open(RESULT_PATH, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    print("\nRAG evaluation data generated successfully!")
    print("Results saved to:", RESULT_PATH)


if __name__ == "__main__":
    run_rag_evaluation()
