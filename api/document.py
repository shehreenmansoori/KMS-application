from pathlib import Path
from uuid import UUID
from fastapi import APIRouter, HTTPException, Depends
from api.auth import get_current_user, UserDB
from db.qdrant import delete_document

from db.mongodb import (get_all_documents,get_document,delete_document_record)

router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)

@router.get("/")
def get_documents(current_user: UserDB = Depends(get_current_user)):

    if not current_user.organization_id:
        raise HTTPException(
            status_code=403,
            detail="You do not belong to an organization"
        )
    return get_all_documents(current_user.organization_id)

@router.get("/{document_id}")
def get_document_status(document_id: UUID,current_user: UserDB = Depends(get_current_user)):

    if not current_user.organization_id:
        raise HTTPException(
            status_code=403,
            detail="You do not belong to an organization"
        )
    
    document = get_document(
        str(document_id),
        current_user.organization_id
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )
    return document

@router.delete("/{document_id}")
def remove_document(document_id: UUID,current_user: UserDB = Depends(get_current_user)):
     
    if not current_user.organization_id:
        raise HTTPException(
            status_code=403,
            detail="You do not belong to an organization"
        )
    
    organization_id = current_user.organization_id
    document_id = str(document_id)
    document = get_document(document_id,organization_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )
    # Prevent deletion while ingestion may be pending
    if document["status"] in [
        "queued",
        "processing",
        "publish_unconfirmed"
    ]:
        raise HTTPException(
            status_code=409,
            detail="Document ingestion is pending or uncertain"
        )

    delete_document(document_id,organization_id)  # Delete vectors from Qdrant, if present
    file_path = Path("uploads") / f"{document_id}.pdf" # Delete physical PDF
    file_path.unlink(missing_ok=True)
    delete_document_record(document_id,organization_id)  # Delete MongoDB record

    return {
        "message": "Document deleted successfully",
        "document_id": document_id
    }