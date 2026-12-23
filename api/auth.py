import os
import jwt

from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import (
    OAuth2PasswordBearer,
    OAuth2PasswordRequestForm
)
from pydantic import BaseModel, Field, EmailStr
from jwt.exceptions import InvalidTokenError
from passlib.context import CryptContext
from pymongo.errors import DuplicateKeyError
from dotenv import load_dotenv
from db.mongodb import users_collection,organizations_collection

load_dotenv()

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is not configured")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="auth/token"
)

#-----------------validation-----------------------------------

class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: str


class UserCreate(BaseModel):
    username: str = Field(min_length=3)
    email: EmailStr
    password: str = Field(min_length=8)
    organization_id: str


class User(BaseModel):
    username: str
    email: EmailStr
    disabled: bool = False
    organization_id: Optional[str] = None
    role: Optional[str] = None


class UserDB(User):
    hashed_password: str

#----------------functions-----------------------------------

def verify_pwd(plain_pwd, hashed_pwd):
    return pwd_context.verify(
        plain_pwd,
        hashed_pwd
    )

def get_pwd_hash(password):
    return pwd_context.hash(password)

def get_user(username: str):
    user_data = users_collection.find_one({
        "username": username
    })
    if user_data:
        return UserDB(**user_data)
    return None

def authenticate_user(username: str, password: str):
    user = get_user(username)
    if not user:
        return False

    if len(password.encode("utf-8")) > 72: #doesnt exceed bcrypt limit (limit of bytes are 72)
        return False

    if not verify_pwd(password, user.hashed_password):
        return False

    if user.disabled:
        return False

    return user

def create_access_token(data: dict,expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )
    return encoded_jwt

def get_current_user(token: str = Depends(oauth2_scheme)):

    credential_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]}
        )

        username = payload.get("sub")

        if not isinstance(username, str) or not username:
            raise credential_exception

    except InvalidTokenError:
        raise credential_exception

    user = get_user(username)

    if user is None:
        raise credential_exception

    if user.disabled:
        raise HTTPException(
            status_code=403,
            detail="User account is disabled"
        )

    return user

#--------------------endpoints----------------------------------------------------

@router.post("/register", status_code=201)
def register_user(user: UserCreate):

    existing_user = users_collection.find_one({
        "username": user.username
    })

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Username already exists"
        )

    if len(user.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=400,
            detail="Password is too long for bcrypt"
        )

    hashed_password = get_pwd_hash(user.password)

    user_data = {
    "username": user.username,
    "email": str(user.email),
    "hashed_password": hashed_password,
    "disabled": False,
    "organization_id": None,
    "role": None,
    "requested_organization_id": user.organization_id,
    "membership_status": "pending"
}
    
    if not organizations_collection.find_one({
    "organization_id": user.organization_id
    }):
        raise HTTPException(
            status_code=404,
            detail="Organization not found"
        )

    try:
        users_collection.insert_one(user_data)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=400,
            detail="Username already exists"
        )

    return {
    "message": "Registration successful. Awaiting admin approval."
}

@router.post("/token", response_model=Token)
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends()
):
    user = authenticate_user(
        form_data.username,
        form_data.password
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password, or inactive account",
            headers={"WWW-Authenticate": "Bearer"}
        )

    access_token_expires = timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=access_token_expires
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }

@router.get("/me", response_model=User)
def read_current_user(
    current_user: UserDB = Depends(get_current_user)
):
    return current_user