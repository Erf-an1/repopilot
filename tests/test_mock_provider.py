
from repopilot.providers.mock import MockProvider


def test_mock_provider_generates_response():
    provider = MockProvider()

    result = provider.generate("Hello RepoPilot")

    assert result == "Mock response to: Hello RepoPilot"


def test_mock_provider_implements_ai_provider():
    from repopilot.providers.base import AIProvider

    provider = MockProvider()

    assert isinstance(provider, AIProvider)
