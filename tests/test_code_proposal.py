import pytest
from repopilot.code_proposal import (
    CodeChangeProposal,
    CodeProposalResult,
)


def test_proposal_returns_original_modified_and_diff():
    class FakeProvider:
        def generate(self, prompt):
            return "def add(a: int, b: int) -> int:\n    return a + b"

    provider = FakeProvider()
    proposal = CodeChangeProposal(provider)

    result = proposal.create(
        original_code="def add(a, b):\n    return a + b",
        user_request="Add type hints",
    )

    assert isinstance(result, CodeProposalResult)
    assert result.original_code == "def add(a, b):\n    return a + b"
    assert isinstance(result.modified_code, str)
    assert isinstance(result.diff, str)


def test_proposal_uses_generated_code_for_diff():
    class FakeProvider:
        def generate(self, prompt):
            return "def add(a: int, b: int) -> int:\n    return a + b"

    proposal = CodeChangeProposal(FakeProvider())

    result = proposal.create(
        original_code="def add(a, b):\n    return a + b",
        user_request="Add type hints",
    )

    assert "-def add(a, b):" in result.diff
    assert "+def add(a: int, b: int) -> int:" in result.diff


def test_proposal_rejects_empty_input():
    class FakeProvider:
        def generate(self, prompt):
            return "def hello():\n    pass"

    proposal = CodeChangeProposal(FakeProvider())

    try:
        proposal.create(
            original_code="",
            user_request="Add type hints",
        )
    except ValueError:
        pass
    else:
        assert False, "Expected ValueError"


def test_proposal_rejects_invalid_generated_code():
    class FakeProvider:
        def generate(self, prompt):
            return "def broken(\n    return 10"

    proposal = CodeChangeProposal(FakeProvider())

    try:
        proposal.create(
            original_code="def hello():\n    return 'hello'",
            user_request="Break the function",
        )
    except ValueError as error:
        assert "invalid Python code" in str(error)
    else:
        assert False, "Expected ValueError"


def test_proposal_accepts_valid_generated_code():
    class FakeProvider:
        def generate(self, prompt):
            return "def add(a: int, b: int) -> int:\n    return a + b"

    proposal = CodeChangeProposal(FakeProvider())

    result = proposal.create(
        original_code="def add(a, b):\n    return a + b",
        user_request="Add type hints",
    )

    assert result.modified_code.startswith("def add(a: int")
    assert result.diff != ""


def test_proposal_rejects_renamed_function():
    class FakeProvider:
        def generate(self, prompt):
            return "def calculate_volume(radius):\n    return radius ** 3"

    proposal = CodeChangeProposal(FakeProvider())

    try:
        proposal.create(
            original_code="def calculate_area(radius):\n    return radius ** 2",
            user_request="Modify calculate_area",
        )
    except ValueError as error:
        assert "target structure" in str(error).lower()
    else:
        assert False, "Expected ValueError for renamed function"


def test_proposal_rejects_changed_target_type():
    class FakeProvider:
        def generate(self, prompt):
            return "class calculate_area:\n    pass"

    proposal = CodeChangeProposal(FakeProvider())

    try:
        proposal.create(
            original_code="def calculate_area(radius):\n    return radius ** 2",
            user_request="Modify calculate_area",
        )
    except ValueError as error:
        assert "target structure" in str(error).lower()
    else:
        assert False, "Expected ValueError for changed target type"


def test_rejects_additional_top_level_function():
    original_code = """
def calculate_area(radius):
    return radius * radius
"""

    generated_code = """
def calculate_area(radius):
    return radius * radius

def delete_all():
    pass
"""

    class MockProvider:
        def generate(self, prompt):
            return generated_code

    proposal = CodeChangeProposal(MockProvider())

    with pytest.raises(
        ValueError,
        match="invalid target structure",
    ):
        proposal.create(
            original_code=original_code,
            user_request="Add a function",
        )
