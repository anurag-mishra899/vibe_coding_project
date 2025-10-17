import json

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlmodel import Session

from ..config import get_settings
from ..database import get_session
from ..dependencies import get_current_user
from ..llm import LLMGenerationError, LLMNotConfiguredError
from ..models import ChatSession, User
from ..schemas import (
    ChatMessageRead,
    ChatSessionCreate,
    ChatSessionRead,
    QuestionPayload,
)
from ..services.chat import ChatService
from ..services.chat_sessions import (
    create_session,
    get_session_or_404,
    list_messages,
    list_sessions,
    record_message,
    build_llm_context,
)

router = APIRouter(prefix="/sessions", tags=["sessions"])

FALLBACK_MESSAGE = (
    "I'm having trouble reaching my finance knowledge right now. "
    "Please try again later."
)


@router.get("", response_model=list[ChatSessionRead])
def get_sessions(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[ChatSessionRead]:
    sessions = list_sessions(session, current_user)
    return [ChatSessionRead.from_orm(item) for item in sessions]


@router.post("", response_model=ChatSessionRead, status_code=201)
def create_chat_session(
    payload: ChatSessionCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> ChatSessionRead:
    chat_session = create_session(session, current_user, payload.title)
    return ChatSessionRead.from_orm(chat_session)


@router.get("/{session_id}/messages", response_model=list[ChatMessageRead])
def get_chat_messages(
    session_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[ChatMessageRead]:
    chat_session = get_session_or_404(session, current_user, session_id)
    messages = list_messages(session, chat_session)
    return [ChatMessageRead.from_orm(message) for message in messages]


@router.post("/{session_id}/messages")
async def send_message(
    session_id: int,
    payload: QuestionPayload,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
    settings=Depends(get_settings),
):
    chat_session = get_session_or_404(session, current_user, session_id)
    if not payload.question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty.",
        )

    existing_messages = list_messages(session, chat_session)
    context_history = build_llm_context(payload.question, existing_messages)

    session_id_value = chat_session.id
    user_message = record_message(session, session_id_value, "user", payload.question)

    chat_service = ChatService(settings=settings)
    async def event_stream():
        yield json.dumps({"type": "status", "message": "thinking"}) + "\n"
        chunks: list[str] = []
        try:
            async for chunk in chat_service.stream_answer(
                payload.question, context=context_history
            ):
                if chunk:
                    chunks.append(chunk)
                    yield json.dumps({"type": "token", "value": chunk}) + "\n"
        except LLMNotConfiguredError:
            chunks.clear()
            fallback = NOT_CONFIGURED_MESSAGE
            chunks.append(fallback)
            yield json.dumps({"type": "token", "value": fallback}) + "\n"
        except LLMGenerationError:
            chunks.clear()
            fallback = FALLBACK_MESSAGE
            chunks.append(fallback)
            yield json.dumps({"type": "token", "value": fallback}) + "\n"

        full_answer = "".join(chunks).strip() or FALLBACK_MESSAGE
        assistant_message = record_message(session, session_id_value, "assistant", full_answer)
        yield json.dumps(
            {
                "type": "complete",
                "message": ChatMessageRead.from_orm(assistant_message).dict(),
                "user_message": ChatMessageRead.from_orm(user_message).dict(),
            },
            default=str,
        ) + "\n"

    return StreamingResponse(event_stream(), media_type="application/json")
