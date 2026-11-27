
import json
from pathlib import Path

from ai_service import rewrite_search_query


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "datasets" / "query_rewrite_test_dataset.json"


def run_tests():

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        test_cases = json.load(file)

    print(f"Loaded {len(test_cases)} query rewriting test cases.\n")

    for index, test_case in enumerate(test_cases, start=1):

        question = test_case["question"]
        history = test_case["history"]
        expected_query = test_case["expected_query"]

        actual_query = rewrite_search_query(
            question,
            history
        )

        print("=" * 70)
        print(f"TEST CASE: {index}")
        print(f"CATEGORY: {test_case['category']}")
        print(f"QUESTION: {question}")
        print(f"EXPECTED: {expected_query}")
        print(f"ACTUAL:   {actual_query}")


if __name__ == "__main__":
    run_tests()
