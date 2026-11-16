def calculate_precision_at_k(
    retrieved_chunks,
    relevant_chunk_ids,
    k=3
):
    if k <= 0:
        raise ValueError("K must be greater than 0")

    top_k_chunks = retrieved_chunks[:k]

    relevant_count = sum(
        1
        for chunk in top_k_chunks
        if chunk["chunk_id"] in relevant_chunk_ids
    )

    precision = relevant_count / k

    return precision
def calculate_recall_at_k(
    retrieved_chunks,
    relevant_chunk_ids,
    k=3
):
    if k <= 0:
        raise ValueError("K must be greater than 0")

    if not relevant_chunk_ids:
        raise ValueError("Relevant chunk IDs cannot be empty")

    top_k_chunks = retrieved_chunks[:k]

    relevant_count = sum(
        1
        for chunk in top_k_chunks
        if chunk["chunk_id"] in relevant_chunk_ids
    )

    recall = relevant_count / len(relevant_chunk_ids)

    return recall