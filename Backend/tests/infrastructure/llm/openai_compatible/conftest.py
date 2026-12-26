from __future__ import annotations

import pytest

from .adapter_support import PROVIDERS, Provider


@pytest.fixture(params=PROVIDERS, ids=lambda provider: provider.provider_id)
def provider(request: pytest.FixtureRequest) -> Provider:
    """Every provider the composition root builds adapters for."""

    return request.param
