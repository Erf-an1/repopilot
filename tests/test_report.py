from pathlib import Path

from repopilot.context import RepositoryContext
from repopilot.report import generate_report


def test_generate_report_contains_project_summary():
    context = RepositoryContext(
        project_path=Path("sample_project"),
        files=["main.py", "helpers.py"],
        analysis={
            "main.py": {
                "functions": [
                    {"name": "main"},
                    {"name": "calculate"},
                ],
                "classes": [
                    {"name": "Calculator"},
                ],
                "imports": [
                    {"module": "helpers"},
                ],
            },
            "helpers.py": {
                "functions": [
                    {"name": "clean"},
                ],
                "classes": [],
                "imports": [],
            },
        },
        dependencies={
            "main.py": ["helpers.py"],
            "helpers.py": [],
        },
        cycles=[],
    )

    report = generate_report(context)

    assert "sample_project" in report
    assert "Python files: 2" in report
    assert "Functions: 3" in report
    assert "Classes: 1" in report
    assert "Imports: 1" in report
    assert "Internal dependencies: 1" in report


def test_generate_report_contains_error_details():
    context = RepositoryContext(
        project_path=Path("sample_project"),
        errors=[
            {
                "file": "broken.py",
                "type": "SyntaxError",
                "message": "invalid syntax",
            }
        ],
    )

    report = generate_report(context)

    assert "Syntax errors: 1" in report
    assert "broken.py" in report
    assert "SyntaxError" in report
    assert "invalid syntax" in report


def test_generate_report_contains_circular_dependencies():
    context = RepositoryContext(
        project_path=Path("sample_project"),
        dependencies={
            "first.py": ["second.py"],
            "second.py": ["first.py"],
        },
        cycles=[
            ["first.py", "second.py", "first.py"]
        ],
    )

    report = generate_report(context)

    assert "Circular dependencies: 1" in report
    assert "first.py" in report
    assert "second.py" in report
