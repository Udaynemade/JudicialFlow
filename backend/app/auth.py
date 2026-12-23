
"""JudicialFlow authentication: JWT, password hashing and user roles."""

import os
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import bcrypt
from bson import ObjectId
from bson.errors import InvalidId
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import BaseModel, EmailStr, Field
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

load_dotenv()

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

JWT_SECRET = os.getenv("JWT_SECRET", "").strip()
JWT_ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 1440

MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
MONGODB_DATABASE = os.getenv(
    "MONGODB_DATABASE", "judicial_case_prioritization"
)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login"
)

_client = None


def get_users_collection():
    """Connect only when an authentication endpoint is used."""
    global _client

    if not JWT_SECRET or len(JWT_SECRET) < 32:
        raise HTTPException(
            status_code=500,
            detail="JWT_SECRET is not configured correctly.",
        )

    if not MONGODB_URI:
        raise HTTPException(
            status_code=503,
            detail="MONGODB_URI is missing from backend/.env.",
        )

    try:
        if _client is None:
            _client = MongoClient(
                MONGODB_URI,
                serverSelectionTimeoutMS=3000,
                connectTimeoutMS=3000,
            )

        database = _client[MONGODB_DATABASE]
        database.command("ping")
        users = database["users"]
        users.create_index("email", unique=True)
        return users

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="MongoDB is unavailable. Check your connection settings.",
        )


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: str = "lawyer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


def public_user(user):
    return {
        "id": str(user["_id"]),
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
    }


def create_token(user_id):
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def auth_response(user):
    return {
        "access_token": create_token(user["_id"]),
        "token_type": "bearer",
        "user": public_user(user),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: SignupRequest):
    name = payload.name.strip()
    email = str(payload.email).strip().lower()
    role = payload.role.strip().lower()

    if len(name) < 2:
        raise HTTPException(422, "Enter your full name.")

    # Public signup must never grant Judge/Admin privileges.
    if role not in {"lawyer", "court_staff"}:
        raise HTTPException(
            status_code=403,
            detail="This role cannot be selected during public signup.",
        )

    users = get_users_collection()

    password_hash = bcrypt.hashpw(
        payload.password.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")

    user = {
        "name": name,
        "email": email,
        "password_hash": password_hash,
        "role": role,
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        )

    user["_id"] = result.inserted_id
    return auth_response(user)


@router.post("/login")
def login(payload: LoginRequest):
    users = get_users_collection()
    email = str(payload.email).strip().lower()
    user = users.find_one({"email": email})

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    try:
        valid = bcrypt.checkpw(
            payload.password.encode("utf-8"),
            user["password_hash"].encode("utf-8"),
        )
    except (KeyError, ValueError):
        valid = False

    if not valid:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    return auth_response(user)


def get_current_user(token: str = Depends(oauth2_scheme)):
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Session expired or invalid. Please log in again.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
        )
        user_id = payload.get("sub")

        if not user_id:
            raise unauthorized

        users = get_users_collection()
        user = users.find_one({"_id": ObjectId(user_id)})

    except (JWTError, InvalidId, TypeError, ValueError):
        raise unauthorized

    if not user:
        raise unauthorized

    return public_user(user)


def require_roles(*allowed_roles):
    def role_dependency(user=Depends(get_current_user)):
        if user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission for this action.",
            )
        return user

    return role_dependency


@router.get("/me")
def me(user=Depends(get_current_user)):
    return user
