from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from ..database import get_session
from ..dependencies import get_current_user
from ..schemas import (
    AuthResponse,
    LoginRequest,
    SignupRequest,
    TokenResponse,
    UserProfile,
)
from ..security import create_access_token
from ..services.auth import authenticate_user, create_user, to_user_profile

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=UserProfile, status_code=201)
def signup(payload: SignupRequest, session: Session = Depends(get_session)) -> UserProfile:
    user = create_user(
        session,
        username=payload.username,
        password=payload.password,
        full_name=payload.full_name,
        email=payload.email,
    )
    return to_user_profile(user)


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, session: Session = Depends(get_session)) -> AuthResponse:
    user = authenticate_user(session, payload.username, payload.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )

    token = create_access_token(subject=str(user.id))
    profile = to_user_profile(user)
    return AuthResponse(token=TokenResponse(access_token=token), profile=profile)


@router.post("/logout", status_code=204)
def logout(_: UserProfile = Depends(get_current_user)) -> None:
    # Stateless JWT logout placeholder: clients should discard the token.
    return None
