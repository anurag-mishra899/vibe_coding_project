from __future__ import annotations

import operator
from typing import List

from langgraph.graph import MessagesState
from typing_extensions import Annotated, TypedDict
from pydantic import BaseModel, Field


class FinishResearch(BaseModel):
    """Signal that the research agent has completed a slide."""


class Slide(BaseModel):
    """Section of the powerpoint presentation."""

    name: str = Field(description="Title or header for the slide.")
    description: str = Field(description="Research scope for the slide.")
    content: str = Field(description="Body of the slide in markdown.")
    sources: list[str] = Field(description="List of reference URLs for the slide.")


class SlideState(MessagesState):
    """State tracked while the research agent completes an individual slide."""

    topic: str
    slide: str
    completed_slides: list[Slide]
    source_str: str


class SlideOutputState(TypedDict):
    """Return payload of the research agent graph."""

    completed_slides: list[Slide]
    source_str: str


class Slides(BaseModel):
    """Collection of slide titles defined by the supervisor."""

    slides: List[str] = Field(
        description="Slides of the powerpoint presentation to produce.",
    )


class Introduction(BaseModel):
    """Introduction to the powerpoint presentation."""

    name: str = Field(description="Title for the introduction slide.")
    content: str = Field(
        description="Content of the introduction, giving an overview of the presentation."
    )


class Conclusion(BaseModel):
    """Conclusion to the powerpoint presentation."""

    name: str = Field(description="Title for the conclusion slide.")
    content: str = Field(
        description="Content of the conclusion, summarising the presentation."
    )


class Question(BaseModel):
    """Ask a follow-up question to clarify the presentation scope."""

    question: str = Field(
        description=(
            "A specific question to ask the user to clarify the scope, focus, "
            "or requirements of the presentation."
        )
    )


class FinishPresentation(BaseModel):
    """Signal that the supervisor has completed the presentation."""


class PresentationStateOutput(MessagesState):
    """Final payload emitted by the supervisor graph."""

    final_presentation: str
    slides: list[Slide]
    Introduction: str
    Conclusion: str
    source_str: str


class PresentationState(MessagesState):
    """State tracked while the supervisor orchestrates the presentation."""

    topic: str
    slides: list[str]
    completed_slides: Annotated[list[Slide], operator.add]
    Introduction: str
    Conclusion: str
    final_presentation: str
    source_str: Annotated[str, operator.add]


__all__ = [
    "Conclusion",
    "FinishPresentation",
    "FinishResearch",
    "Introduction",
    "PresentationState",
    "PresentationStateOutput",
    "Question",
    "Slide",
    "SlideOutputState",
    "SlideState",
    "Slides",
]

