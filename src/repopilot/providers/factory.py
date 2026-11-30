from repopilot.providers.mock import MockProvider


def get_provider(provider_name: str):
    name = provider_name.lower()

    if name == "mock":
        return MockProvider()

    raise ValueError(f"Unknown AI provider: {provider_name}")
