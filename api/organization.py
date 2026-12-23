from uuid import uuid4
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Literal

from db.mongodb import (
    organizations_collection,
    users_collection,
    initialize_org_db
)
from api.auth import get_current_user, UserDB

router = APIRouter(
    prefix="/organizations",
    tags=["Organizations"]
)

class OrganizationCreate(BaseModel):
    name: str = Field(min_length=3)

class AddMember(BaseModel):
    username: str

class AddMember(BaseModel):
    username: str
    action: Literal["approve", "reject"]

#--------------------------ORGANIZATION-----------------------------------------
@router.post("/create", status_code=201)
def create_organization(
    organization: OrganizationCreate,
    current_user: UserDB = Depends(get_current_user)
):

    if current_user.organization_id is not None:
        raise HTTPException(
            status_code=400,
            detail="You already belong to an organization"
        )

    organization_id = str(uuid4())

    organization_data = {
        "organization_id": organization_id,
        "name": organization.name,
        "created_by": current_user.username,
        "created_at": datetime.now(timezone.utc)
    }

    organizations_collection.insert_one(organization_data)

    result = users_collection.update_one(
        {
            "username": current_user.username,
            "organization_id": None
        },
        {
            "$set": {
                "organization_id": organization_id,
                "role": "admin"
            }
        }
    )

    if result.matched_count == 0:
        organizations_collection.delete_one({
            "organization_id": organization_id
        })

        raise HTTPException(
            status_code=400,
            detail="You already belong to an organization"
        )

    initialize_org_db(organization_id)

    return {
        "message": "Organization created successfully",
        "organization_id": organization_id,
        "name": organization.name,
        "role": "admin"
    }

#---------------------MEMBER------------------------------

@router.post("/add_member")
def add_member(
    member: AddMember,
    current_user: UserDB = Depends(get_current_user)
):
    if current_user.role != "admin" or not current_user.organization_id:
        raise HTTPException(
            status_code=403,
            detail="Only organization admins can add members"
        )

    user = users_collection.find_one({
        "username": member.username
    })

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    result = users_collection.update_one(
        {
            "username": member.username,
            "organization_id": None
        },
        {
            "$set": {
                "organization_id": current_user.organization_id,
                "role": "member"
            }
        }
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=400,
            detail="User already belongs to an organization"
        )

    return {
        "message": "Member added successfully"
    }

#----------------------ADMIN-------------------------------------

@router.get("/list")
def list_organizations():

    organizations = list(
        organizations_collection.find(
            {},
            {
                "_id": 0,
                "organization_id": 1,
                "name": 1
            }
        )
    )

    return organizations

@router.get("/requests")
def get_requests(
    current_user: UserDB = Depends(get_current_user)
):
    if current_user.role != "admin" or not current_user.organization_id:
        raise HTTPException(403, "Only admins can view requests")

    return list(users_collection.find(
        {
            "requested_organization_id": current_user.organization_id,
            "membership_status": "pending"
        },
        {
            "_id": 0,
            "username": 1,
            "email": 1
        }
    ))

@router.post("/respond")
def respond_to_request(member: AddMember,current_user: UserDB = Depends(get_current_user)):
    
    if current_user.role != "admin" or not current_user.organization_id:
        raise HTTPException(403, "Only admins can respond to requests")

    approved = member.action == "approve"

    result = users_collection.update_one(
        {
            "username": member.username,
            "requested_organization_id": current_user.organization_id,
            "membership_status": "pending",
            "organization_id": None
        },
        {
            "$set": {
                "organization_id": current_user.organization_id if approved else None,
                "role": "member" if approved else None,
                "disabled": not approved,
                "membership_status": "approved" if approved else "rejected",
                "requested_organization_id": None
            }
        }
    )

    if result.matched_count == 0:
        raise HTTPException(404, "Pending request not found")

    return {"message": f"Request {member.action}d"}