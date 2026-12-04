import re
from sqlalchemy import func, desc
from models import DocumentChunk, Document


STOP_WORDS = {
    "what", "is", "the", "a", "an", "of",
    "in", "on", "our", "and", "or", "for",
    "company", "can", "you", "explain", "policy"
}


def keyword_search(
    question: str,
    db,
    top_k: int = 3,
    company_name: str = None,
    user_id: int = None
):
    words = re.findall(r"[a-zA-Z0-9]+", question.lower())

    meaningful_words = [
        word for word in words
        if word not in STOP_WORDS
    ]

    if (
        "cyber" in meaningful_words
        or "security" in meaningful_words
        or "cybersecurity" in meaningful_words
    ):
        meaningful_words.extend([
            "mfa",
            "endpoint",
            "protection",
            "quarterly",
            "access",
            "reviews"
        ])

    meaningful_words = list(dict.fromkeys(meaningful_words))

    if not meaningful_words:
        return []

    tsquery_text = " | ".join(meaningful_words)

    search_vector = func.to_tsvector(
        'english',
        DocumentChunk.chunk_text
    )

    search_query = func.to_tsquery(
        'english',
        tsquery_text
    )

    query = db.query(
        DocumentChunk,
        func.ts_rank(
            search_vector,
            search_query
        ).label("keyword_score")
    ).join(
        Document,
        DocumentChunk.document_id == Document.id
    ).filter(
        search_vector.op("@@")(search_query),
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

    results = query.order_by(
        desc("keyword_score")
    ).limit(top_k).all()

    return [
        {
            "chunk_id": chunk.id,
            "document_id": chunk.document_id,
            "page_number": chunk.page_number,
            "content": chunk.chunk_text,
            "keyword_score": float(score)
        }
        for chunk, score in results
    ]