"""
Dependency injection for authentication.
"""
from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from typing import Optional

from .config import JWT_SECRET_KEY, JWT_ALGORITHM
from .database import SessionLocal
from .models import BusinessUser as User

# OAuth2 scheme for token extraction
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    """
    JWT authentication dependency that scopes every request to one business.
    Returns user info from token.
    
    Raises:
        HTTPException: If token is invalid or user is not found.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        
    except JWTError:
        raise credentials_exception
    
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == int(user_id)).first()
        if user is None:
            raise credentials_exception
        
        return {
            "user_id": user.id,
            "email": user.email,
            "business_id": user.business_id,
            "is_admin": user.is_admin,
        }
    finally:
        db.close()


def require_owner_or_admin(user: dict, resource_business_id: int) -> bool:
    """
    Check if the user has access to the resource based on ownership.
    
    Args:
        user: The authenticated user from get_current_user
        resource_business_id: The business ID of the resource being accessed
        
    Returns:
        bool: True if the user has access, False otherwise
    """
    return user["business_id"] == resource_business_id or user.get("is_admin", False)
