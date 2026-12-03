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