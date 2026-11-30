from repopilot.providers.base import AIProvider


class MockProvider(AIProvider):

    def generate(self, prompt: str) -> str:
        return f"Mock response to: {prompt}"
