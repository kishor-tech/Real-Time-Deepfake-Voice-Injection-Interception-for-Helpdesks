
import os
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from jose import jwt, JWTError
from passlib.context import CryptContext
from pymongo.errors import DuplicateKeyError
from bson import ObjectId
from bson.errors import InvalidId

from app.database.connection import get_auth_users_collection


# ---------------------------------
# Router Configuration
# ---------------------------------

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


# ---------------------------------
# Configuration
# ---------------------------------

SECRET_KEY = os.getenv("JWT_SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is not configured in .env")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

security = HTTPBearer()


# ---------------------------------
# Request Models
# ---------------------------------

class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# ---------------------------------
# Password Functions
# ---------------------------------

def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    return pwd_context.verify(
        plain_password,
        hashed_password
    )


# ---------------------------------
# JWT Functions
# ---------------------------------

def create_access_token(data: dict):

    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({
        "exp": expire
    })

    return jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# ---------------------------------
# User Serialization
# ---------------------------------

def serialize_user(user: dict):

    return {
        "id": str(user["_id"]),
        "name": user["name"],
        "email": user["email"],
        "role": user["role"]
    }


# ---------------------------------
# Customer Registration
# ---------------------------------

@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED
)
async def register(data: RegisterRequest):

    users = get_auth_users_collection()

    email = str(data.email).lower().strip()

    existing_user = await users.find_one({
        "email": email
    })

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered."
        )

    user = {
        "name": data.name.strip(),
        "email": email,
        "password": hash_password(data.password),
        "role": "customer",
        "created_at": datetime.now(timezone.utc),
        "is_active": True
    }

    try:
        result = await users.insert_one(user)

    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered."
        )

    user["_id"] = result.inserted_id

    return {
        "message": "Registration successful.",
        "user": serialize_user(user)
    }


# ---------------------------------
# Login - Agent and Customer
# ---------------------------------

@router.post("/login")
async def login(data: LoginRequest):

    users = get_auth_users_collection()

    email = str(data.email).lower().strip()

    user = await users.find_one({
        "email": email
    })

    if not user or not verify_password(
        data.password,
        user["password"]
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been disabled."
        )

    token = create_access_token({
        "sub": str(user["_id"]),
        "role": user["role"]
    })

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(user)
    }


# ---------------------------------
# Current Authenticated User
# ---------------------------------

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    token = credentials.credentials

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = payload.get("sub")

        if not user_id:
            raise credentials_exception

    except JWTError:
        raise credentials_exception

    try:
        object_id = ObjectId(user_id)

    except (InvalidId, TypeError):
        raise credentials_exception

    users = get_auth_users_collection()

    user = await users.find_one({
        "_id": object_id
    })

    if not user or not user.get("is_active", True):
        raise credentials_exception

    return user


# ---------------------------------
# Role-Based Authorization
# ---------------------------------

def require_role(required_role: str):

    async def role_checker(
        current_user: dict = Depends(get_current_user)
    ):

        if current_user.get("role") != required_role:

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied. Insufficient permissions."
            )

        return current_user

    return role_checker


# ---------------------------------
# Get Logged-in User
# ---------------------------------

@router.get("/me")
async def get_me(
    current_user: dict = Depends(get_current_user)
):

    return {
        "user": serialize_user(current_user)
    }


# ---------------------------------
# Logout
# ---------------------------------

@router.post("/logout")
async def logout(
    current_user: dict = Depends(get_current_user)
):

    return {
        "message": "Logout successful."
    }


# ---------------------------------
# Agent Dashboard Access Test
# ---------------------------------

@router.get("/agent-dashboard")
async def agent_dashboard(
    current_agent: dict = Depends(require_role("agent"))
):

    return {
        "message": "Welcome to VoiceGuard Agent Dashboard",
        "user": serialize_user(current_agent)
    }


# ---------------------------------
# Customer Dashboard Access Test
# ---------------------------------

@router.get("/customer-dashboard")
async def customer_dashboard(
    current_customer: dict = Depends(require_role("customer"))
):

    return {
        "message": "Welcome to VoiceGuard Customer Dashboard",
        "user": serialize_user(current_customer)
    }
