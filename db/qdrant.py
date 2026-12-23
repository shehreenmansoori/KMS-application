import os
from uuid import uuid4
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    MatchValue,
    PointStruct,
    VectorParams,
    Filter,
    PayloadSchemaType
)

load_dotenv()

client = QdrantClient(
    url=os.getenv("QDRANT_URL"),
    api_key=os.getenv("QDRANT_API_KEY")
)


def get_collection_name(organization_id):
    return f"org_{organization_id}"

def create_collection(vector_size: int,organization_id):

    collection_name = get_collection_name(organization_id)
    if not client.collection_exists(collection_name):
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=vector_size,
                distance=Distance.COSINE
            )
        )

    collection = client.get_collection(collection_name)

    if "document_id" not in collection.payload_schema:
        client.create_payload_index(
            collection_name=collection_name,
            field_name="document_id",
            field_schema=PayloadSchemaType.KEYWORD,
            wait=True
        )


def store_embeddings(embeddings,organization_id):
    collection_name = get_collection_name(organization_id)

    points = [
        PointStruct(
            id=str(uuid4()),
            vector=item["embedding"],
            payload={
                "text": item["text"],
                "document_id": item["document_id"],
                "filename": item["filename"],
                "chunk_index": item["chunk_index"]
            }
        )
        for item in embeddings
    ]

    client.upsert(
        collection_name=collection_name,
        points=points
    )


def get_payloads(organization_id):
    collection_name = get_collection_name(organization_id)

    if not client.collection_exists(collection_name):
        return

    offset = None

    while True:
        points, offset = client.scroll(
            collection_name=collection_name,
            limit=100,
            with_payload=True,
            with_vectors=False,
            offset=offset
        )

        for point in points:
            yield point.payload or {}

        if offset is None:
            break


def list_documents(organization_id):

    documents = {}

    for payload in get_payloads(organization_id):

        document_id = payload.get("document_id")

        if document_id is None:
            continue

        if document_id not in documents:
            documents[document_id] = {
                "document_id": document_id,
                "filename": payload["filename"],
                "chunks": 0
            }

        documents[document_id]["chunks"] += 1

    return list(documents.values())


def delete_document(document_id,organization_id):
    collection_name = get_collection_name(organization_id)

    if not client.collection_exists(collection_name):
        return False

    document_filter = Filter(
        must=[
            FieldCondition(
                key="document_id",
                match=MatchValue(value=document_id)
            )
        ]
    )

    points, _ = client.scroll(
        collection_name=collection_name,
        scroll_filter=document_filter,
        limit=1
    )

    if not points:
        return False

    client.delete(
        collection_name=collection_name,
        points_selector=document_filter,
        wait=True
    )

    return True


def list_chunks(organization_id):

    chunks = []

    for payload in get_payloads(organization_id):

        text = payload.get("text")

        if not text or not text.strip():
            continue

        chunks.append({
            "text": text,
            "document_id": payload.get("document_id", "Unknown"),
            "filename": payload.get("filename", "Unknown"),
            "chunk_index": payload.get("chunk_index", "Unknown")
        })

    return chunks