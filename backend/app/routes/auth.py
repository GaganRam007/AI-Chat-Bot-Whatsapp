"""
Authentication Routes

POST /api/auth/login - Rate-limited login endpoint
"""
from __future__ import annotations

from fastapi import APIRouter, Request, Response, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr

from ..services.auth_service import authenticate_user, create_access_token
from ..config import JWT_ACCESS_TOKEN_EXPIRE_MINUTES
from ..utils.limiter import limiter
from datetime import timedelta

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    email: str
    business_id: int


@router.post("/login", response_model=LoginResponse)
@limiter.limit("20/minute")
async def login(request: Request, login_data: LoginRequest) -> LoginResponse:
    """
    Authenticate a user and return a JWT access token.
    
    Rate limited to 20 requests per minute.
    """
    user = authenticate_user(login_data.email, login_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user["user_id"]), "email": user["email"], "business_id": user["business_id"]},
        expires_delta=access_token_expires,
    )
    
    return LoginResponse(
        access_token=access_token,
        user_id=user["user_id"],
        email=user["email"],
        business_id=user["business_id"],
    )