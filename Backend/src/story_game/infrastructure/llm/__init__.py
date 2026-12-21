"""Infrastructure adapters for the storygame."""

from .prompt_sets import FilePromptSetCatalog
from .prompts import FilePromptPackageCatalog

__all__ = ["FilePromptPackageCatalog", "FilePromptSetCatalog"]
