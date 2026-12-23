from ingestion.embedding import model
from db.qdrant import client, get_collection_name

def vector_search(query: str, organization_id:str,limit: int = 5):
    collection_name = get_collection_name(organization_id)

    if not client.collection_exists(collection_name):
        return []

    query_embedding = model.encode(query).tolist()

    results = client.query_points(
        collection_name=collection_name,
        query=query_embedding,
        limit=limit,
        with_payload=True
    )

    chunks = []

    for point in results.points:

        payload = point.payload or {}
        text = payload.get("text", "")

        if not text or not text.strip():
            continue

        chunks.append({
            "text": text,
            "document_id": payload.get("document_id", "Unknown"),
            "filename": payload.get("filename", "Unknown"),
            "chunk_index": payload.get("chunk_index", "Unknown"),
            "score": point.score
        })

    return chunks