"""FastAPI application exposing the chatbot answer endpoint."""

import logging

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import auth, users, sessions
from .config import get_settings
from .database import init_db
from .dependencies import get_current_user
from .llm import LLMGenerationError, LLMNotConfiguredError
from .models import User
from .schemas import AnswerPayload, QuestionPayload
from .services.chat import ChatService

logger = logging.getLogger(__name__)

FALLBACK_MESSAGE = (
    "I'm having trouble reaching my finance knowledge right now. "
    "Please try again in a moment."
)
NOT_CONFIGURED_MESSAGE = (
    "The finance assistant is not fully configured yet. "
    "Please contact the support team to finish setup."
)


def create_app() -> FastAPI:
    init_db()

    app = FastAPI(title="Vibe Coding Chatbot API")
    settings = get_settings()
    chat_service = ChatService(settings=settings)

    def get_chat_service() -> ChatService:
        return chat_service

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router)
    app.include_router(users.router)
    app.include_router(sessions.router)

    @app.get("/health")
    async def health_check() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/answer", response_model=AnswerPayload)
    async def answer_question(
        payload: QuestionPayload,
        current_user: User = Depends(get_current_user),
        service: ChatService = Depends(get_chat_service),
    ) -> AnswerPayload:
        try:
            logger.info("User %s asked: %s", current_user.id, payload.question)
            answer = service.answer(payload.question)
        except LLMNotConfiguredError:
            logger.warning("Azure OpenAI credentials not configured.")
            return AnswerPayload(answer=NOT_CONFIGURED_MESSAGE)
        except LLMGenerationError:
            logger.exception("Azure OpenAI call failed.")
            return AnswerPayload(answer=FALLBACK_MESSAGE)

        return AnswerPayload(answer=answer)

    return app


app = create_app()
