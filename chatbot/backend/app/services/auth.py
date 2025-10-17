"""Authentication and user profile services."""

from typing import Optional

from fastapi import HTTPException, status
from sqlmodel import Session, select

from ..models import User
from ..schemas import UserProfile, UserUpdate
from ..security import get_stored_password, verify_password


def get_user_by_username(session: Session, username: str) -> Optional[User]:
    return session.exec(select(User).where(User.username == username)).first()


def authenticate_user(session: Session, username: str, password: str) -> Optional[User]:
    user = get_user_by_username(session, username)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def create_user(
    session: Session,
    username: str,
    password: str,
    full_name: str | None = None,
    email: str | None = None,
) -> User:
    if get_user_by_username(session, username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists",
        )
    user = User(
        username=username,
        password_hash=get_stored_password(password),
        full_name=full_name,
        email=email,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def to_user_profile(user: User) -> UserProfile:
    return UserProfile(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        email=user.email,
        avatar_url=user.avatar_url,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def apply_user_update(user: User, payload: UserUpdate) -> User:
    updated = payload.dict(exclude_unset=True)
    for field, value in updated.items():
        setattr(user, field, value)
    user.touch()
    return user
