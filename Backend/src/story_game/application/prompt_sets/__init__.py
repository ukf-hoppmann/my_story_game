"""Prompt sets: several prompt texts of one package version, switched by an admin.

Self-contained on purpose: removing this package and its single wiring point
in the composition root removes the feature.
"""

from .errors import PromptSetError, PromptSetErrorKind
from .models import (
    DEFAULT_PROMPT_SET,
    PromptSetInfo,
    PromptSetOverview,
    PromptSetReference,
    split_stored_version,
    stored_package_version,
)
from .operations import (
    ListPromptSets,
    ListPromptSetsRequest,
    PromptSetOperations,
    SelectPromptSet,
    SelectPromptSetRequest,
)
from .ports import (
    ActivePromptSetReader,
    ActivePromptSetWriter,
    PromptSetSource,
    PromptSetStoreError,
)
from .scoping import (
    ActiveSetPackageSource,
    ActiveSetPromptReader,
    ActiveSetPromptWriter,
    PromptSetSeedSource,
)

__all__ = [
    "ActivePromptSetReader",
    "ActivePromptSetWriter",
    "ActiveSetPackageSource",
    "ActiveSetPromptReader",
    "ActiveSetPromptWriter",
    "DEFAULT_PROMPT_SET",
    "ListPromptSets",
    "ListPromptSetsRequest",
    "PromptSetError",
    "PromptSetErrorKind",
    "PromptSetInfo",
    "PromptSetOperations",
    "PromptSetOverview",
    "PromptSetReference",
    "PromptSetSeedSource",
    "PromptSetSource",
    "PromptSetStoreError",
    "SelectPromptSet",
    "SelectPromptSetRequest",
    "split_stored_version",
    "stored_package_version",
]
