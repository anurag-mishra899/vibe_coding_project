"""Helpers for managing chat sessions and messages."""

from __future__ import annotations

from typing import List, Optional

from fastapi import HTTPException, status
from sqlmodel import Session, select

from ..models import ChatMessage, ChatSession, User

STOPWORDS = {
    "the",
    "is",
    "and",
    "of",
    "to",
    "a",
    "in",
    "for",
    "on",
    "with",
    "that",
    "this",
    "it",
    "as",
    "an",
    "be",
    "are",
}


def list_sessions(session: Session, user: User) -> List[ChatSession]:
    statement = (
        select(ChatSession)
        .where(ChatSession.user_id == user.id)
        .order_by(ChatSession.updated_at.desc())
    )
    return list(session.exec(statement))


def create_session(session: Session, user: User, title: Optional[str] = None) -> ChatSession:
    if not title:
        count = len(
            list(session.exec(select(ChatSession).where(ChatSession.user_id == user.id)))
        )
        title = f"Conversation {count + 1}"

    chat_session = ChatSession(user_id=user.id, title=title)
    session.add(chat_session)
    session.commit()
    session.refresh(chat_session)
    return chat_session


def get_session_or_404(session: Session, user: User, session_id: int) -> ChatSession:
    chat_session = session.get(ChatSession, session_id)
    if not chat_session or chat_session.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found",
        )
    return chat_session


def list_messages(session: Session, chat_session: ChatSession) -> List[ChatMessage]:
    statement = (
        select(ChatMessage)
        .where(ChatMessage.session_id == chat_session.id)
        .order_by(ChatMessage.created_at.asc())
    )
    return list(session.exec(statement))


def record_message(session: Session, session_id: int, role: str, content: str) -> ChatMessage:
    chat_session = session.get(ChatSession, session_id)
    if not chat_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found",
        )

    message = ChatMessage(session_id=session_id, role=role, content=content)
    session.add(message)
    chat_session.touch()
    session.add(chat_session)
    session.commit()
    session.refresh(message)
    return message


def build_llm_context(question: str, messages: List[ChatMessage], limit: int = 3) -> List[dict[str, str]]:
    if not is_same_topic(question, messages):
        return []
    pairs = recent_history_pairs(messages, limit=limit)
    return [{"user": user, "assistant": assistant} for user, assistant in pairs]


def _tokenize(text: str) -> set[str]:
    return {
        token
        for token in "".join(char if char.isalnum() else " " for char in text.lower()).split()
        if token not in STOPWORDS and len(token) > 2
    }


def is_same_topic(question: str, history: List[ChatMessage], threshold: float = 0.35) -> bool:
    """Determine if the question relates to recent assistant responses."""
    if not history:
        return False

    last_assistant = next(
        (message for message in reversed(history) if message.role == "assistant"), None
    )
    if not last_assistant:
        return False

    question_tokens = _tokenize(question)
    assistant_tokens = _tokenize(last_assistant.content)
    if not question_tokens or not assistant_tokens:
        return False

    overlap = len(question_tokens & assistant_tokens)
    similarity = overlap / max(len(question_tokens), 1)
    return similarity >= threshold


def recent_history_pairs(messages: List[ChatMessage], limit: int = 3) -> List[tuple[str, str]]:
    """Return the most recent user/assistant pairs up to limit."""
    pairs: List[tuple[str, str]] = []
    user_text: Optional[str] = None
    assistant_text: Optional[str] = None

    for message in messages:
        if message.role == "user":
            if user_text and assistant_text:
                pairs.append((user_text, assistant_text))
            user_text = message.content
            assistant_text = None
        elif message.role == "assistant" and user_text is not None:
            assistant_text = message.content

    if user_text and assistant_text:
        pairs.append((user_text, assistant_text))

    return pairs[-limit:]
