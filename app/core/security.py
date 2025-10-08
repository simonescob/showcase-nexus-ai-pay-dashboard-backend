from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import stripe
from app.core.config import settings
from app.db.session import get_db
from app.models.user import User

# Password hashing context with bcrypt configuration
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    # Fix bcrypt version compatibility issues
    bcrypt__ident="2b",
    bcrypt__rounds=10,
    bcrypt__min_rounds=8,
    bcrypt__max_rounds=12
)

# JWT security scheme
security = HTTPBearer()

# Initialize Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password."""
    # Handle bcrypt 72-byte limitation by truncating if necessary
    password_bytes = password.encode('utf-8')
    original_length = len(password_bytes)

    if original_length > 72:
        # Truncate to exactly 72 bytes to avoid bcrypt error
        password = password_bytes[:72].decode('utf-8', errors='ignore')
        print(f"DEBUG: Truncated password from {original_length} to 72 bytes")

    try:
        result = pwd_context.hash(password)
        print(f"DEBUG: Successfully hashed password (length: {len(password.encode('utf-8'))} bytes)")
        return result
    except ValueError as e:
        if "password cannot be longer than 72 bytes" in str(e):
            # Final fallback: truncate even more aggressively
            password = password_bytes[:71].decode('utf-8', errors='ignore')
            print(f"DEBUG: Final fallback truncation to 71 bytes")
            return pwd_context.hash(password)
        raise


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create a JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Get the current user from JWT token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            credentials.credentials, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    return user


def check_subscription_tier(user: User, required_tier: str) -> bool:
    """Check if user has required subscription tier."""
    tier_order = {"free": 0, "pro": 1, "enterprise": 2}
    user_tier_level = tier_order.get(user.subscription_tier, 0)
    required_tier_level = tier_order.get(required_tier, 0)
    return user_tier_level >= required_tier_level