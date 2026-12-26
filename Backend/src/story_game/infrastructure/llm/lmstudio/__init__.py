"""LM Studio's connection settings.

The task adapters are shared by every provider, see
``infrastructure.llm.openai_compatible``; this package holds only what is
LM Studio's own.
"""

from .settings import lmstudio_settings

__all__ = ["lmstudio_settings"]
