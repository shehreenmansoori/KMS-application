import os
from pymongo import MongoClient
from dotenv import load_dotenv
from datetime import datetime, timezone

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")

if not MONGO_URI:
    raise ValueError("MONGO_URI is missing from .env")

client = MongoClient(MONGO_URI)
db = client["kms"]

users_collection = db["users"]
users_collection.create_index("username", unique=True)

organizations_collection = db["organizations"]
organizations_collection.create_index("organization_id", unique=True)
#------------------------------------------------

def get_org_db(organization_id):
    return client[f"org_{organization_id.replace('-', '')}"]

def initialize_org_db(organization_id):
    org_db = get_org_db(organization_id)
    org_db["documents"].create_index("document_id",unique=True)

# ---------------- CHAT HISTORY ----------------

def get_history(session_id,organization_id,username):
    chat_collection = get_org_db(organization_id)["chat_history"]

    messages = chat_collection.find(
        {
            "session_id": session_id,
         "username":username
        },
        {"_id": 0, "role": 1, "content": 1}).sort([("created_at", 1), ("_id", 1)])
    return list(messages)


def add_messages(session_id, role, content,organization_id,username):
    chat_collection = get_org_db(organization_id)["chat_history"]
    chat_collection.insert_one({
        "session_id": session_id,
        "username":username,
        "role": role,
        "content": content,
        "created_at": datetime.now(timezone.utc)
    })


# ---------------- DOCUMENT MANAGEMENT ----------------

def create_document(document_id, filename, organization_id):

    org_db = get_org_db(organization_id)

    org_db["documents"].insert_one({
        "document_id": document_id,
        "filename": filename,
        "status": "queued",
        "chunks": 0,
        "vectors": 0,
        "error": None,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    })


def update_document_status(document_id, status,organization_id, **kwargs,):
    document_collection = get_org_db(organization_id)["documents"]
    document_collection.update_one(
        {"document_id": document_id},
        {
            "$set": {
                "status": status,
                "updated_at": datetime.now(timezone.utc),
                **kwargs
            }
        }
    )


def get_document(document_id, organization_id):
    document_collection = get_org_db(organization_id)["documents"]

    return document_collection.find_one(
        {"document_id": document_id},
        {"_id": 0}
    )


def get_all_documents(organization_id):
    document_collection = get_org_db(organization_id)["documents"]

    return list(
        document_collection.find(
            {},
            {"_id": 0}
        )
    )


def delete_document_record(document_id, organization_id):
    document_collection = get_org_db(organization_id)["documents"]

    document_collection.delete_one(
        {"document_id": document_id}
    )