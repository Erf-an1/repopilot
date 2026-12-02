from repopilot.code_generator import CodeGenerator
from repopilot.providers.mock import MockProvider


def test_code_generator_creates_proposal():
    provider = MockProvider()
    generator = CodeGenerator(provider)

    proposal = generator.generate(
        original_code="def add(a, b):\n    return a + b",
        user_request="Add type hints",
    )

    assert proposal is not None
    assert isinstance(proposal, str)


def test_code_generator_rejects_empty_code():
    provider = MockProvider()
    generator = CodeGenerator(provider)

    try:
        generator.generate(
            original_code="",
            user_request="Add type hints",
        )
    except ValueError:
        pass
    else:
        assert False, "Expected ValueError"


def test_code_generator_rejects_empty_request():
    provider = MockProvider()
    generator = CodeGenerator(provider)

    try:
        generator.generate(
            original_code="def add(a, b):\n    return a + b",
            user_request="",
        )
    except ValueError:
        pass
    else:
        assert False, "Expected ValueError"