"""Global admin setting: which account at the image provider renders new images.

The accounts with their addresses and tokens are configured on the server;
the application knows only their ids and labels.
"""

from .errors import ImageAccountError, ImageAccountErrorKind
from .models import (
    ImageAccount,
    ImageAccountSelection,
    ImageAccountsView,
    active_account_id,
)
from .operations import (
    GetImageAccounts,
    GetImageAccountsRequest,
    ImageAccountOperations,
    SelectImageAccount,
    SelectImageAccountRequest,
)
from .ports import (
    ImageAccountDirectory,
    ImageAccountDirectoryError,
    ImageAccountSelectionReader,
    ImageAccountSelectionWriter,
    ImageAccountStoreError,
)

__all__ = [
    "GetImageAccounts",
    "GetImageAccountsRequest",
    "ImageAccount",
    "ImageAccountDirectory",
    "ImageAccountDirectoryError",
    "ImageAccountError",
    "ImageAccountErrorKind",
    "ImageAccountOperations",
    "ImageAccountSelection",
    "ImageAccountSelectionReader",
    "ImageAccountSelectionWriter",
    "ImageAccountStoreError",
    "ImageAccountsView",
    "SelectImageAccount",
    "SelectImageAccountRequest",
    "active_account_id",
]
