from uuid import uuid4
from pathlib import Path

from fastapi import UploadFile, APIRouter, File, HTTPException, Depends
from starlette.concurrency import run_in_threadpool
from messaging.producer import publish_task
from api.auth import get_current_user, UserDB

from db.mongodb import create_document, get_org_db, get_document

router = APIRouter(
    prefix="/upload",
    tags=["upload"]
)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@router.post("/", status_code=202)
async def upload_pdf(file: UploadFile = File(...),current_user: UserDB = Depends(get_current_user)):
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    document_id = str(uuid4())
    filename = f"{document_id}.pdf" #instead of random names
    file_path = UPLOAD_DIR / filename

    if not current_user.organization_id:
        raise HTTPException(
            status_code=403,
            detail="You do not belong to an organization"
        )

    organization_id = current_user.organization_id
    document_collection = get_org_db(organization_id)["documents"]

    # Save the PDF locally
    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())

    # Create document record in MongoDB
    await run_in_threadpool(        #allow sync processing in async endpoint
        create_document,
        document_id,
        file.filename,
        organization_id
    )

    # Publish ingestion task to RabbitMQ
    try:
        await run_in_threadpool(
            publish_task,
            pdf_path=file_path.resolve(),
            document_id=document_id,
            filename=file.filename,
            organization_id=organization_id
        )

    except Exception as e:

        print("Publishing failed:", e)

        # Only update if the consumer has not started processing
        await run_in_threadpool(
            document_collection.update_one,
            {
                "document_id": document_id,
                "status": "queued"
            },
            {
                "$set": {
                    "status": "publish_unconfirmed",
                    "error": str(e)
                }
            }
        )

        raise HTTPException(
            status_code=503,
            detail="Could not confirm PDF ingestion task"
        )

    return {
        "message": "PDF uploaded and queued successfully",
        "document_id": document_id,
        "filename": file.filename,
        "status": "queued"
    }

@router.get("/status/{document_id}")
def document_status(
    document_id: str,
    current_user: UserDB = Depends(get_current_user)
):
    if not current_user.organization_id:
        raise HTTPException(403, "Organization required")

    document = get_document(
        document_id,
        current_user.organization_id
    )

    if not document:
        raise HTTPException(404, "Document not found")

    return document