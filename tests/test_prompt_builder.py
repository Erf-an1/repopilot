from repopilot.prompt_builder import build_prompt


def test_build_prompt_includes_user_request():
    prompt = build_prompt(
        user_request="Explain the calculate_area function",
        selected_context="Function: calculate_area(radius)",
    )

    assert "Explain the calculate_area function" in prompt


def test_build_prompt_includes_selected_context():
    prompt = build_prompt(
        user_request="Explain this function",
        selected_context="def calculate_area(radius): return 3.14 * radius ** 2",
    )

    assert "def calculate_area(radius)" in prompt


def test_build_prompt_does_not_require_full_repository():
    selected_context = "File: calculator.py\nFunction: add(a, b)"

    prompt = build_prompt(
        user_request="Explain the add function",
        selected_context=selected_context,
    )

    assert selected_context in prompt
    assert "Explain the add function" in prompt