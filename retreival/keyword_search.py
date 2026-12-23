import re
from rank_bm25 import BM25Okapi
from db.qdrant import list_chunks


def tokenize(text): #list of words instead of sentences
    return re.findall(r"\b\w+\b", text.lower())


def keyword_search(question,organization_id, limit=10):
    chunks = list_chunks(organization_id)

    if not chunks:
        return []

    corpus = [ #collection of text
        tokenize(chunk["text"])
        for chunk in chunks
    ]

    bm25 = BM25Okapi(corpus)

    scores = bm25.get_scores(
        tokenize(question)
    )

    results = []

    for chunk, score in zip(chunks, scores): #pairs two elements into two lists
        chunk["score"] = float(score)
        results.append(chunk)

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:limit]