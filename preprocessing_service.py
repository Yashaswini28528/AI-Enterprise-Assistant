from collections import Counter
import re


def find_duplicate_lines(text: str):
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    line_counts = Counter(lines)

    duplicates = {
        line: count
        for line, count in line_counts.items()
        if count > 1
    }

    return duplicates

def normalize_text(text: str):
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def find_duplicate_paragraphs(text: str):
    paragraphs = [
        paragraph.strip()
        for paragraph in text.split("\n\n")
        if paragraph.strip()
    ]

    normalized_paragraphs = [
        normalize_text(paragraph)
        for paragraph in paragraphs
    ]

    from collections import Counter

    paragraph_counts = Counter(normalized_paragraphs)

    duplicates = {
        paragraph: count
        for paragraph, count in paragraph_counts.items()
        if count > 1
    }

    return duplicates
def find_duplicate_sentences(text: str):
    sentences = re.split(r'(?<=[.!?])\s+', text)

    normalized_sentences = [
        normalize_text(sentence)
        for sentence in sentences
        if sentence.strip()
    ]

    from collections import Counter

    sentence_counts = Counter(normalized_sentences)

    duplicates = {
        sentence: count
        for sentence, count in sentence_counts.items()
        if count > 1
    }

    return duplicates

def remove_duplicate_sentences(text: str):
    sentences = re.split(r'(?<=[.!?])\s+', text)

    unique_sentences = []
    seen = set()

    for sentence in sentences:
        cleaned_sentence = sentence.strip()

        if not cleaned_sentence:
            continue

        normalized = normalize_text(cleaned_sentence)

        if normalized not in seen:
            seen.add(normalized)
            unique_sentences.append(cleaned_sentence)

    return " ".join(unique_sentences)