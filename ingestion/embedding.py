from sentence_transformers import SentenceTransformer
from uuid import uuid4

MODEL = "sentence-transformers/all-MiniLM-L6-v2"

model = SentenceTransformer(MODEL)


def embed_text(chunks, document_id, filename):

    embeddings = []

    if not chunks:
        return embeddings

    vectors = model.encode(
        chunks,
        batch_size=16,
        show_progress_bar=True
    )

    for chunk, vector in zip(chunks, vectors):

        embeddings.append({
            "text": chunk,
            "embedding": vector.tolist(),
            "document_id": document_id,
            "filename": filename,
            "chunk_index": str(uuid4())
        })

    return embeddings