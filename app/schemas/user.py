from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from uuid import UUID


# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None


class UserCreate(UserBase):
    password: str
    first_name: str
    last_name: str


class LoginCredentials(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None


class UserInDBBase(UserBase):
    id: UUID
    subscription_tier: str
    stripe_customer_id: Optional[str]
    created_at: datetime
    first_name: Optional[str] = None
    last_name: Optional[str] = None

    class Config:
        from_attributes = True


class User(UserInDBBase):
    pass


class UserInDB(UserInDBBase):
    hashed_password: str


# Token Schemas
class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None


# Task Schemas
class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    completed: bool = False


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None


class Task(TaskBase):
    id: UUID
    user_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


# Subscription Plan Schema
class Plan(BaseModel):
    id: str
    name: str
    price: str
    features: List[str]
    description: str


class PlanList(BaseModel):
    plans: List[Plan]


# Analytics Schema
class AnalyticsResponse(BaseModel):
    completed: int
    pending: int
    trend: List[dict]  # List of data points for charts
    advanced_data: Optional[dict] = None  # For pro/enterprise users only


# Stripe Payment Intent Schemas
class PaymentIntentRequest(BaseModel):
    payment_method_id: str
    email: EmailStr
    plan: Optional[str] = None
    amount: Optional[int] = None  # Amount in cents


class PaymentIntentResponse(BaseModel):
    client_secret: str
    status: str
    success: bool


# API Response Schemas
class APIResponse(BaseModel):
    """Base API response schema with consistent structure."""
    error: bool
    message: str
    data: Optional[dict] = None


class RegisterResponse(APIResponse):
    """Response schema for user registration."""
    data: Optional[User] = None


class LoginResponse(APIResponse):
    """Response schema for user login."""
    data: Optional[Token] = None