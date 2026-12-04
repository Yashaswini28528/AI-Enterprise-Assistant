
import re


def split_text_into_chunks(
    text: str,
    chunk_size: int = 500,
    overlap: int = 100
):
    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    chunks = []

    step = chunk_size - overlap

    # Identify PDF pages using the [PAGE n] markers
    page_pattern = r"\[PAGE\s+(\d+)\]"

    matches = list(re.finditer(page_pattern, text))

    if matches:
        pages = []

        for index, match in enumerate(matches):
            start = match.end()
            end = (
                matches[index + 1].start()
                if index + 1 < len(matches)
                else len(text)
            )

            page_number = int(match.group(1))
            page_text = text[start:end].strip()

            pages.append((page_number, page_text))

    else:
        # DOCX and TXT files have no PDF page markers
        pages = [(None, text)]

    # Split each page into chunks
    for page_number, page_text in pages:
        start = 0

        while start < len(page_text):
            end = start + chunk_size
            chunk_text = page_text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "content": chunk_text,
                    "page_number": page_number
                })

            start += step

    return chunks
