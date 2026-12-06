from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from database import get_db, User
from security import verify_password
import jwt
import os
from datetime import datetime, timedelta

router = APIRouter()
bearer_scheme = HTTPBearer(auto_error=False)


def get_secret_key() -> str:
    secret_key = os.getenv("SECRET_KEY")
    if not secret_key:
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured. Set the SECRET_KEY environment variable."
        )
    if len(secret_key) < 32:
        raise HTTPException(
            status_code=503,
            detail="SECRET_KEY must contain at least 32 characters."
        )
    return secret_key


def create_token(user_id: int, facility_id: int) -> str:
    payload = {
        "user_id": user_id,
        "facility_id": facility_id,
        "exp": datetime.utcnow() + timedelta(days=7)
    }
    return jwt.encode(payload, get_secret_key(), algorithm="HS256")


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    try:
        payload = jwt.decode(credentials.credentials, get_secret_key(), algorithms=["HS256"])
        user_id = payload.get("user_id")
        facility_id = payload.get("facility_id")
        if not user_id or not facility_id:
            raise HTTPException(status_code=401, detail="Invalid authentication token")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Authentication token has expired")
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid authentication token")

    user = db.query(User).filter(User.id == user_id, User.facility_id == facility_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User account is unavailable")
    return user


def ensure_facility_access(user: User, facility_id: int) -> None:
    if user.facility_id != facility_id:
        raise HTTPException(status_code=403, detail="You do not have access to this facility")


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=100)
    password: str = Field(min_length=1, max_length=128)


@router.post("/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not user.is_active or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_token(user.id, user.facility_id)
    return {
        "token": token,
        "user": {"id": user.id, "name": user.name, "facility_id": user.facility_id}
    }
