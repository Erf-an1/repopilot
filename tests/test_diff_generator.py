from repopilot.diff_generator import generate_diff


def test_generate_diff_shows_code_changes():
    original = "def add(a, b):\n    return a + b"
    modified = "def add(a: int, b: int) -> int:\n    return a + b"

    diff = generate_diff(original, modified)

    assert "-def add(a, b):" in diff
    assert "+def add(a: int, b: int) -> int:" in diff


def test_generate_diff_returns_empty_string_when_unchanged():
    code = "def add(a, b):\n    return a + b"

    diff = generate_diff(code, code)

    assert diff == ""


def test_generate_diff_handles_empty_code():
    diff = generate_diff("", "def hello():\n    pass")

    assert "+def hello():" in diff
    assert "+    pass" in diff


def test_generate_diff_rejects_invalid_input():
    try:
        generate_diff(None, "def hello():\n    pass")
    except ValueError:
        pass
    else:
        assert False, "Expected ValueError"