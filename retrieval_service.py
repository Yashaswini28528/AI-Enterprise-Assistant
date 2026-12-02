import numpy as np
from embedding_service import generate_embedding
from models import DocumentChunk, Document


def calculate_similarity(vector1, vector2):
    vector1 = np.array(vector1)
    vector2 = np.array(vector2)

    similarity = np.dot(vector1, vector2) / (
        np.linalg.norm(vector1) * np.linalg.norm(vector2)
    )

    return float(similarity)


def retrieve_relevant_chunks(
    question: str,
    db,
    top_k: int = 3,
    company_name: str = None,
    min_similarity: float = 0.15,
    user_id: int = None
):
    question_embedding = generate_embedding(question)

    query = db.query(DocumentChunk).join(
        Document,
        DocumentChunk.document_id == Document.id
    ).filter(
        DocumentChunk.embedding.isnot(None),
        Document.status == "active"
    )

    # Public documents + this user's private documents
    if user_id is not None:
        query = query.filter(
            (Document.user_id.is_(None)) |
            (Document.user_id == user_id)
        )
    else:
        query = query.filter(Document.user_id.is_(None))

    if company_name is not None:
        query = query.filter(
            Document.company_name == company_name
        )

    chunks = query.all()

    results = []

    for chunk in chunks:
        similarity = calculate_similarity(
            question_embedding,
            chunk.embedding
        )

        if similarity >= min_similarity:
            results.append({
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "page_number": chunk.page_number,
                "content": chunk.chunk_text,
                "similarity": similarity
            })

    results.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    return results[:top_k]