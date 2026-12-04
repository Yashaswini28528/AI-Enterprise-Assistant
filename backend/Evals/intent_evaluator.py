
import json
from pathlib import Path

from ai_service import detect_message_intent


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "datasets" / "intent_test_dataset.json"
RESULT_PATH = BASE_DIR / "datasets" / "intent_evaluation_results.json"


def evaluate_intents():
    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    results = []
    correct = 0

    for index, test_case in enumerate(dataset, start=1):
        message = test_case["message"]
        expected = test_case["expected_intent"]

        print(f"\nTest case {index}/{len(dataset)}")
        print(f"Message: {message}")

        predicted = detect_message_intent(message)

        is_correct = predicted == expected

        if is_correct:
            correct += 1

        results.append({
            "message": message,
            "expected_intent": expected,
            "predicted_intent": predicted,
            "correct": is_correct
        })

        print(f"Expected: {expected}")
        print(f"Predicted: {predicted}")
        print(f"Correct: {is_correct}")

    accuracy = correct / len(dataset) if dataset else 0

    output = {
        "total_test_cases": len(dataset),
        "correct_predictions": correct,
        "incorrect_predictions": len(dataset) - correct,
        "accuracy": accuracy,
        "results": results
    }

    with open(RESULT_PATH, "w", encoding="utf-8") as file:
        json.dump(output, file, indent=2, ensure_ascii=False)

    print("\n========== INTENT EVALUATION ==========")
    print(f"Total test cases: {len(dataset)}")
    print(f"Correct: {correct}")
    print(f"Incorrect: {len(dataset) - correct}")
    print(f"Accuracy: {accuracy:.2%}")
    print(f"\nResults saved to: {RESULT_PATH}")


if __name__ == "__main__":
    evaluate_intents()
