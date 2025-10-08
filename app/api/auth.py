from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from typing import Optional
from datetime import timedelta
import stripe
from app.db.session import get_db
from app.schemas.user import UserCreate, User, Token, Task, RegisterResponse, LoginResponse, LoginCredentials
from app.crud.user import get_user_by_email, create_user
from app.core.security import verify_password, create_access_token, get_password_hash, get_current_user
from app.core.config import settings
from slowapi import Limiter
from slowapi.util import get_remote_address

# Rate limiting
limiter = Limiter(key_func=get_remote_address)

router = APIRouter(prefix="/auth", tags=["auth"])

# Initialize Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY


@router.post("/register", response_model=RegisterResponse)
async def register(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user."""
    try:
        # Check if user already exists
        db_user = get_user_by_email(db, user.email)
        if db_user:
            return RegisterResponse(
                error=True,
                message="Email already registered",
                data=None
            )

        # Create new user
        db_user = create_user(db, user)
        return RegisterResponse(
            error=False,
            message="User registered successfully",
            data=db_user
        )
    except Exception as e:
        return RegisterResponse(
            error=True,
            message=f"Registration failed: {str(e)}",
            data=None
        )


@router.post("/login", response_model=LoginResponse)
async def login(user_credentials: LoginCredentials, db: Session = Depends(get_db)):
    """Authenticate user and return access token."""
    try:
        user = get_user_by_email(db, user_credentials.email)
        if not user or not verify_password(user_credentials.password, user.hashed_password):
            return LoginResponse(
                error=True,
                message="Incorrect email or password",
                data=None
            )

        # Create access token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.email}, expires_delta=access_token_expires
        )

        token_data = Token(access_token=access_token, token_type="bearer")
        return LoginResponse(
            error=False,
            message="Login successful",
            data=token_data
        )
    except Exception as e:
        return LoginResponse(
            error=True,
            message=f"Login failed: {str(e)}",
            data=None
        )


@router.get("/me", response_model=User)
async def read_users_me(current_user: User = Depends(get_current_user)):
    """Get current user profile."""
    return current_user