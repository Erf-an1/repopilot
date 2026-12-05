import pytest

from repopilot.code_validator import validate_python_code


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