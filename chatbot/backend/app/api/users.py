from fastapi import APIRouter, Depends
from sqlmodel import Session

from ..database import get_session
from ..dependencies import get_current_user
from ..models import User
from ..schemas import UserProfile, UserUpdate
from ..services.auth import apply_user_update, to_user_profile

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserProfile)
def get_profile(current_user: User = Depends(get_current_user)) -> UserProfile:
    return to_user_profile(current_user)


@router.patch("/me", response_model=UserProfile)
def update_profile(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> UserProfile:
    user = apply_user_update(current_user, payload)
    session.add(user)
    session.commit()
    session.refresh(user)
    return to_user_profile(user)
