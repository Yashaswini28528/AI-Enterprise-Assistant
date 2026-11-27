from retrieval_service import retrieve_relevant_chunks
from keyword_search_service import keyword_search
from mmr_service import select_relevant_chunks


def hybrid_search(
    question: str,
    db,
    top_k: int = 3,
    candidate_k: int = 10,
    company_name: str = None
):
    # Get semantic search results
    semantic_results = retrieve_relevant_chunks(
        question=question,
        db=db,
        top_k=10,
        company_name=company_name
    )

    # Get keyword search results
    keyword_results = keyword_search(
        question=question,
        db=db,
        top_k=10,
        company_name=company_name
    )

    # Debug semantic scores
    print("\n--- SEMANTIC SEARCH SCORES ---")
    for result in semantic_results:
        print(
            "Chunk:", result["chunk_id"],
            "Similarity:", result["similarity"]
        )

    # Debug keyword scores
    print("\n--- KEYWORD SEARCH SCORES ---")
    for result in keyword_results:
        print(
            "Chunk:", result["chunk_id"],
            "Keyword Score:", result["keyword_score"]
        )

    combined_results = {}

    # Add semantic rankings
    for rank, result in enumerate(semantic_results, start=1):
        chunk_id = result["chunk_id"]

        combined_results[chunk_id] = {
            **result,
            "semantic_similarity": result["similarity"],
            "keyword_score": 0.0,
            "hybrid_score": 1 / (60 + rank)
        }

    # Add keyword rankings
    for rank, result in enumerate(keyword_results, start=1):
        chunk_id = result["chunk_id"]

        if chunk_id not in combined_results:
            combined_results[chunk_id] = {
                **result,
                "semantic_similarity": 0.0,
                "keyword_score": result["keyword_score"],
                "hybrid_score": 0.0
            }

        combined_results[chunk_id]["keyword_score"] = (
            result["keyword_score"]
        )

        combined_results[chunk_id]["hybrid_score"] += (
            1 / (60 + rank)
        )

    # Sort by combined ranking
    results = sorted(
        combined_results.values(),
        key=lambda item: item["hybrid_score"],
        reverse=True
    )

        # Sort by combined ranking
    results = sorted(
        combined_results.values(),
        key=lambda item: item["hybrid_score"],
        reverse=True
    )

    # Select final chunks using MMR
    candidates = results[:candidate_k]

    final_results = select_relevant_chunks(
        candidates=candidates,
        db=db,
        top_k=top_k
    )

    return final_results