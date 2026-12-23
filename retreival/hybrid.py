from retreival.keyword_search import keyword_search
from retreival.reranker import rerank
from retreival.vector_search import vector_search

def hybrid_search(question,organization_id,limit=5):

    vector_results = vector_search(
        question,
        organization_id=organization_id,
        limit = 10
    )

    keyword_results = keyword_search(
        question,
        organization_id=organization_id,
        limit=10
    )

    merged = {}

    for chunk in vector_results:
        key = (
            chunk["document_id"],
            chunk["chunk_index"]
        )

        merged[key]=chunk

    for chunk in keyword_results:
        key = (
            chunk["document_id"],
            chunk["chunk_index"]
        )

        if key not in merged:
            merged[key]=chunk

    results = list(
        merged.values()
    )

    results = rerank(
        question,
        results
    )

    return results[:limit]