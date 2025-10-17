"""
Deep Researcher package.

This package exposes helpers to build and run the LangGraph based
research workflow that powers the PowerPoint generation pipeline.
"""

from .config import Settings, load_settings
from .main import run_research

__all__ = ["Settings", "load_settings", "run_research"]

