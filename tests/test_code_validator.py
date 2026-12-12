import pytest

from repopilot.code_validator import (
    validate_python_code,
    validate_target_structure,
)


def test_valid_python_code():
    code = "def add(a, b):\n    return a + b"

    assert validate_python_code(code) is True


def test_invalid_python_code():
    code = "def add(a, b)\n    return a + b"

    assert validate_python_code(code) is False


def test_empty_code_is_invalid():
    assert validate_python_code("") is False


def test_non_string_input_is_invalid():
    assert validate_python_code(None) is False


def test_valid_class_code():
    code = """
class User:
    def __init__(self, name):
        self.name = name
"""

    assert validate_python_code(code) is True


def test_valid_indented_method_code():
    code = (
        "    def calculate_area(self, radius):\n"
        "        return radius * radius"
    )

    assert validate_python_code(code) is True

def test_target_structure_rejects_additional_top_level_function():
    original_code = """
def calculate_area(radius):
    return radius * radius
"""

    modified_code = """
def calculate_area(radius):
    return radius * radius

def delete_all():
    pass
"""

    assert validate_target_structure(
        original_code,
        modified_code,
    ) is False


def test_target_structure_allows_adding_method_to_class():
    original_code = """
class Calculator:
    def calculate(self, value):
        return value
"""

    modified_code = """
class Calculator:
    def calculate(self, value):
        return value

    def reset(self):
        return 0
"""

    assert validate_target_structure(
        original_code,
        modified_code,
    ) is True


@pytest.mark.parametrize(
    ("original_code", "modified_code"),
    [
        (None, "def hello():\n    pass"),
        ("def hello():\n    pass", None),
        ("", "def hello():\n    pass"),
        ("def hello():\n    pass", ""),
    ],
)
def test_target_structure_rejects_invalid_input(
    original_code,
    modified_code,
):
    assert validate_target_structure(
        original_code,
        modified_code,
    ) is False
