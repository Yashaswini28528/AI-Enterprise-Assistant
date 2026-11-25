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
    company_name: str = None
):
    words = re.findall(r"[a-zA-Z0-9]+", question.lower())

    meaningful_words = [
        word for word in words
        if word not in STOP_WORDS
    ]

    # Expand cybersecurity-related search terms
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

    # Remove duplicate keywords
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
    ).filter(
        search_vector.op("@@")(search_query)
    )

    # Restrict search to documents belonging to the company
    if company_name is not None:
        company_document_ids = db.query(Document.id).filter(
            Document.company_name == company_name
        ).all()

        document_ids = [row[0] for row in company_document_ids]

        query = query.filter(
            DocumentChunk.document_id.in_(document_ids)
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