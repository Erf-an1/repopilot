import pytest

from repopilot.providers.factory import get_provider
from repopilot.providers.mock import MockProvider
from repopilot.providers.lm_studio import LMStudioProvider


def test_get_provider_returns_mock_provider():
    provider = get_provider("mock")

    assert isinstance(provider, MockProvider)


def test_get_provider_is_case_insensitive():
    provider = get_provider("MOCK")

    assert isinstance(provider, MockProvider)


def test_get_provider_returns_lm_studio_provider():
    provider = get_provider("lm_studio")

    assert isinstance(provider, LMStudioProvider)


def test_get_provider_rejects_unknown_provider():
    with pytest.raises(ValueError):
        get_provider("unknown")