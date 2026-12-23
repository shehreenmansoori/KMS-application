from ingestion.chunk import chunk_pdf
from ingestion.embedding import embed_text
from db.qdrant import store_embeddings, create_collection

def ingest_pdf(pdf_path,document_id,filename,organization_id):
    chunks = chunk_pdf(pdf_path)

    embeddings = embed_text(chunks,document_id=document_id,filename=filename)
    if embeddings:
        vector_size = len(embeddings[0]["embedding"])
        create_collection(vector_size,organization_id) #Creates the organization's Qdrant collection
        store_embeddings(embeddings,organization_id) #Stores vectors in the organization's collection

    return{
        "chunks":len(chunks),
        "vectors":len(embeddings)
    }