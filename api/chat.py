from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from api.auth import UserDB, get_current_user
from db.mongodb import get_history, get_org_db
from rag.pipeline import ask

router = APIRouter(prefix="/chat",tags=["chat"])

class ChatRequest(BaseModel):
    question:str
    session_id:str | None = None

@router.post("/")
def chat(request: ChatRequest,current_user: UserDB = Depends(get_current_user)):

    if not current_user.organization_id:
        raise HTTPException(
            status_code=403,
            detail="You do not belong to an organization"
        )

    session_id = request.session_id or str(uuid4())

    answer = ask(
        request.question,
        session_id=session_id,
        organization_id=current_user.organization_id,
        username=current_user.username
    )

    return {
        "session_id": session_id,
        **answer
    }

# ---------------- GET ALL CONVERSATIONS ----------------

@router.get("/conversations")
def get_conversations(
    current_user: UserDB = Depends(get_current_user)
):

    if not current_user.organization_id:
        raise HTTPException(403, "Organization required")

    db = get_org_db(current_user.organization_id)

    conversations = db["chat_history"].aggregate([

        {
            "$match": {
                "username": current_user.username,
                "role": "user"
            }
        },

        {"$sort": {"created_at": 1, "_id": 1}},

        {
            "$group": {
                "_id": "$session_id",
                "title": {"$first": "$content"},
                "updated_at": {"$last": "$created_at"}
            }
        },

        {"$sort": {"updated_at": -1}},

        {
            "$project": {
                "_id": 0,
                "session_id": "$_id",
                "title": 1
            }
        }
    ])

    return list(conversations)


# ---------------- GET CHAT MESSAGES ----------------

@router.get("/conversations/messages")
def get_messages(
    session_id: str,
    current_user: UserDB = Depends(get_current_user)
):

    if not current_user.organization_id:
        raise HTTPException(403, "Organization required")

    return get_history(
        session_id,
        current_user.organization_id,
        current_user.username
    )
