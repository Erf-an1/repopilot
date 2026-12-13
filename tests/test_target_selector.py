import pytest

from repopilot.target_selector import TargetSelector
from repopilot.context import RepositoryContext


def test_selector_finds_function_by_name_in_request(tmp_path):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 3,
                    },
                    {
                        "name": "calculate_diameter",
                        "line": 5,
                        "end_line": 7,
                    },
                ],
                "classes": [],
            }
        },
    )

    selector = TargetSelector()

    result = selector.select_target(
        context,
        "Add input validation to calculate_area function",
    )

    assert result is not None
    assert result["name"] == "calculate_area"
    assert result["type"] == "function"


def test_selector_returns_none_for_ambiguous_targets(tmp_path):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "circle.py": {
                "functions": [
                    {"name": "calculate_area", "line": 1, "end_line": 2}
                ],
                "classes": [],
            },
            "rectangle.py": {
                "functions": [
                    {"name": "calculate_area", "line": 1, "end_line": 2}
                ],
                "classes": [],
            },
        },
    )

    selector = TargetSelector()

    result = selector.select_target(
        context,
        "Add validation to calculate_area",
    )

    assert result is None


def test_selector_returns_none_when_target_not_found(tmp_path):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {"name": "calculate_area", "line": 1, "end_line": 2}
                ],
                "classes": [],
            }
        },
    )

    selector = TargetSelector()

    result = selector.select_target(
        context,
        "Add validation to calculate_temperature",
    )

    assert result is None


def test_selector_rejects_empty_request(tmp_path):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={},
    )

    selector = TargetSelector()

    with pytest.raises(ValueError, match="cannot be empty"):
        selector.select_target(context, "")


def test_selector_finds_class_by_name_in_request():
    from repopilot.target_selector import TargetSelector
    from repopilot.context import RepositoryContext

    context = RepositoryContext(
        project_path=".",
        analysis={
            "geometry.py": {
                "functions": [],
                "classes": [
                    {
                        "name": "Circle",
                        "line": 1,
                        "end_line": 5,
                    }
                ],
            }
        },
    )

    selector = TargetSelector()

    result = selector.select_target(
        context=context,
        user_request="Add validation to Circle",
    )

    assert result is not None
    assert result["name"] == "Circle"
    assert result["type"] == "class"
def test_selector_finds_snake_case_name_from_separate_words(tmp_path):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 3,
                    },
                    {
                        "name": "calculate_diameter",
                        "line": 5,
                        "end_line": 7,
                    },
                ],
                "classes": [],
            }
        },
    )

    result = TargetSelector().select_target(
        context,
        "calculate area should reject negative radius",
    )

    assert result is not None
    assert result["name"] == "calculate_area"


def test_selector_does_not_match_name_inside_another_word(tmp_path):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "validation.py": {
                "functions": [
                    {
                        "name": "add",
                        "line": 1,
                        "end_line": 2,
                    },
                ],
                "classes": [],
            }
        },
    )

    result = TargetSelector().select_target(
        context,
        "Update the address validation logic",
    )

    assert result is None


def test_selector_prefers_full_name_over_partial_word_match(tmp_path):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 3,
                    },
                    {
                        "name": "calculate_diameter",
                        "line": 5,
                        "end_line": 7,
                    },
                ],
                "classes": [],
            }
        },
    )

    result = TargetSelector().select_target(
        context,
        "Add validation to calculate area",
    )

    assert result is not None
    assert result["name"] == "calculate_area"


def test_selector_returns_none_when_only_shared_word_matches(tmp_path):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 3,
                    },
                    {
                        "name": "calculate_diameter",
                        "line": 5,
                        "end_line": 7,
                    },
                ],
                "classes": [],
            }
        },
    )

    result = TargetSelector().select_target(
        context,
        "Explain the calculate functions",
    )

    assert result is None



def test_selector_prefers_target_in_explicit_file(tmp_path):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "main.py": {
                "functions": [
                    {"name": "greet", "line": 1, "end_line": 3},
                ],
                "classes": [],
            },
            "add.py": {
                "functions": [
                    {"name": "add", "line": 1, "end_line": 3},
                ],
                "classes": [],
            },
            "subtract.py": {
                "functions": [
                    {"name": "add", "line": 1, "end_line": 3},
                ],
                "classes": [],
            },
        },
    )

    result = TargetSelector().select_target(
        context,
        "Modify greet in main.py to provide add and subtract operations",
    )

    assert result is not None
    assert result["name"] == "greet"
    assert result["file"] == "main.py"


def test_selector_returns_none_for_duplicate_names_in_same_file(tmp_path):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "main.py": {
                "functions": [
                    {"name": "calculate", "line": 1, "end_line": 3},
                    {"name": "calculate", "line": 5, "end_line": 7},
                ],
                "classes": [],
            },
        },
    )

    result = TargetSelector().select_target(
        context,
        "Modify calculate in main.py",
    )

    assert result is None


def test_selector_returns_none_when_explicit_file_does_not_exist(tmp_path):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "main.py": {
                "functions": [
                    {"name": "greet", "line": 1, "end_line": 3},
                ],
                "classes": [],
            },
            "add.py": {
                "functions": [
                    {"name": "add", "line": 1, "end_line": 3},
                ],
                "classes": [],
            },
        },
    )

    result = TargetSelector().select_target(
        context,
        "Modify greet in missing.py",
    )

    assert result is None
