from retrieval_service import calculate_similarity
from models import DocumentChunk


def select_relevant_chunks(
    candidates,
    db,
    top_k: int = 3,
    lambda_param: float = 0.85
):

    if not candidates or top_k <= 0:
        return []

    candidate_ids = [
        candidate["chunk_id"]
        for candidate in candidates
    ]

    chunks = db.query(DocumentChunk).filter(
        DocumentChunk.id.in_(candidate_ids)
    ).all()

    embeddings = {
        chunk.id: chunk.embedding
        for chunk in chunks
    }

    # Remove candidates without embeddings
    candidates = [
        candidate
        for candidate in candidates
        if embeddings.get(candidate["chunk_id"]) is not None
    ]

    if not candidates:
        return []

    # Normalize hybrid relevance scores
    hybrid_scores = [
        candidate["hybrid_score"]
        for candidate in candidates
    ]

    min_score = min(hybrid_scores)
    max_score = max(hybrid_scores)

    relevance_scores = {}

    for candidate in candidates:

        score = candidate["hybrid_score"]

        if max_score == min_score:
            normalized_score = 1.0
        else:
            normalized_score = (
                (score - min_score) /
                (max_score - min_score)
            )

        relevance_scores[candidate["chunk_id"]] = normalized_score

    # Initialize selection
    selected = []
    remaining = candidates.copy()

    # MMR selection loop
    while remaining and len(selected) < top_k:

        best_candidate = None
        best_mmr_score = float("-inf")

        for candidate in remaining:

            chunk_id = candidate["chunk_id"]

            relevance = relevance_scores[chunk_id]

            if selected:

                redundancy = max(
                    calculate_similarity(
                        embeddings[chunk_id],
                        embeddings[selected_chunk["chunk_id"]]
                    )
                    for selected_chunk in selected
                )

            else:
                redundancy = 0.0

            mmr_score = (
                lambda_param * relevance
                - (1 - lambda_param) * redundancy
            )
            print(
    "Chunk:", chunk_id,
    "| Relevance:", round(relevance, 4),
    "| Redundancy:", round(redundancy, 4),
    "| MMR:", round(mmr_score, 4)
)

            if mmr_score > best_mmr_score:

                best_mmr_score = mmr_score
                best_candidate = candidate

        selected.append(best_candidate)
        print("MMR SELECTED CHUNK:", best_candidate["chunk_id"])
        remaining.remove(best_candidate)

    return selected