from repopilot.providers.mock import MockProvider
from repopilot.providers.lm_studio import LMStudioProvider


def get_provider(provider_name: str):
    name = provider_name.lower()

    if name == "mock":
        return MockProvider()

    if name == "lm_studio":
        return LMStudioProvider()

    raise ValueError(f"Unknown AI provider: {provider_name}")