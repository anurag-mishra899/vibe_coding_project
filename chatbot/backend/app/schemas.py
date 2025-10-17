"""Pydantic models for request and response payloads."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class QuestionPayload(BaseModel):
    question: str = Field(..., min_length=1, description="User question text")


class AnswerPayload(BaseModel):
    answer: str


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserProfile(BaseModel):
    id: int
    username: str
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    avatar_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, max_length=120)
    email: Optional[EmailStr] = None
    avatar_url: Optional[str] = Field(default=None, max_length=255)


class AuthResponse(BaseModel):
    token: TokenResponse
    profile: UserProfile


class SignupRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=3, max_length=128)
    full_name: Optional[str] = Field(default=None, max_length=120)
    email: Optional[EmailStr] = None


class ChatSessionCreate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=120)


class ChatSessionRead(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class ChatMessageRead(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    created_at: datetime

    class Config:
        orm_mode = True


class ChatMessageBatch(BaseModel):
    messages: list[ChatMessageRead]


__all__ = [
    "QuestionPayload",
    "AnswerPayload",
    "LoginRequest",
    "TokenResponse",
    "AuthResponse",
    "SignupRequest",
    "UserProfile",
    "UserUpdate",
    "ChatSessionCreate",
    "ChatSessionRead",
    "ChatMessageRead",
    "ChatMessageBatch",
]
