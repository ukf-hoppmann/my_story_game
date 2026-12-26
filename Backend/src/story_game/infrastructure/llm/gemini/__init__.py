"""Gemini's connection settings.

The task adapters are shared by every provider, see
``infrastructure.llm.openai_compatible``; this package holds only what is
Gemini's own.
"""

from .settings import gemini_settings

__all__ = ["gemini_settings"]
