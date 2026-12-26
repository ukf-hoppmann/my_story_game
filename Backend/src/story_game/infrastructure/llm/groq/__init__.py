"""Groq's connection settings.

The task adapters are shared by every provider, see
``infrastructure.llm.openai_compatible``; this package holds only what is
Groq's own.
"""

from .settings import groq_settings

__all__ = ["groq_settings"]
