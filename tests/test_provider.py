
import pytest

from repopilot.providers.base import AIProvider


def test_ai_provider_requires_generate_method():
    class IncompleteProvider(AIProvider):
        pass

    with pytest.raises(TypeError):
        IncompleteProvider()


def test_ai_provider_can_be_implemented():
    class FakeProvider(AIProvider):
        def generate(self, prompt: str) -> str:
            return f"Response to: {prompt}"

    provider = FakeProvider()

    result = provider.generate("Hello")

    assert result == "Response to: Hello"
