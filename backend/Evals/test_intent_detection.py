
import json
from pathlib import Path

from ai_service import detect_message_intent


# File paths
BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "datasets" / "intent_test_dataset.json"
RESULT_PATH = BASE_DIR / "datasets" / "intent_evaluation_results.json"


# Load test dataset
with open(DATASET_PATH, "r", encoding="utf-8") as file:
    test_cases = json.load(file)


results = []
correct_count = 0

print(f"Loaded {len(test_cases)} test cases.\n")


# Run intent evaluation
for index, test_case in enumerate(test_cases, start=1):

    message = test_case["message"]
    expected_intent = test_case["expected_intent"]

    predicted_intent = detect_message_intent(message)

    is_correct = predicted_intent == expected_intent

    if is_correct:
        correct_count += 1

    results.append({
        "message": message,
        "expected_intent": expected_intent,
        "predicted_intent": predicted_intent,
        "correct": is_correct
    })

    status = "PASS" if is_correct else "FAIL"

    print(f"{index}/{len(test_cases)} - {status}")
    print(f"Message: {message}")
    print(f"Expected: {expected_intent}")
    print(f"Predicted: {predicted_intent}")
    print("-" * 50)


# Calculate accuracy
accuracy = correct_count / len(test_cases) * 100 if test_cases else 0


# Save evaluation results
evaluation_output = {
    "total_test_cases": len(test_cases),
    "correct_predictions": correct_count,
    "incorrect_predictions": len(test_cases) - correct_count,
    "accuracy_percentage": round(accuracy, 2),
    "results": results
}

with open(RESULT_PATH, "w", encoding="utf-8") as file:
    json.dump(evaluation_output, file, indent=2, ensure_ascii=False)


# Final summary
print("\n========== INTENT EVALUATION COMPLETED ==========")
print(f"Total test cases: {len(test_cases)}")
print(f"Correct predictions: {correct_count}")
print(f"Incorrect predictions: {len(test_cases) - correct_count}")
print(f"Accuracy: {accuracy:.2f}%")
print(f"\nResults saved to: {RESULT_PATH}")
