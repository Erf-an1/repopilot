
from pathlib import Path

from repopilot.context import RepositoryContext


def test_repository_context_creation():
    context = RepositoryContext(
        project_path=Path("sample_project")
    )

    assert context.project_path == Path("sample_project")
    assert context.files == []
    assert context.analysis == {}
    assert context.dependencies == {}
    assert context.cycles == []


def test_repository_context_has_independent_defaults():
    context1 = RepositoryContext(
        project_path=Path("project1")
    )

    context2 = RepositoryContext(
        project_path=Path("project2")
    )

    context1.files.append("main.py")
    context1.dependencies["main.py"] = ["helpers.py"]

    assert context2.files == []
    assert context2.dependencies == {}


def test_analyze_repository_integration(tmp_path):
    from repopilot.context import analyze_repository

    (tmp_path / "helpers.py").write_text(
        "def clean(value):\n"
        "    return value.strip()\n",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "from helpers import clean\n\n"
        "def main():\n"
        "    return clean(' hello ')\n",
        encoding="utf-8",
    )

    context = analyze_repository(tmp_path)

    assert context.project_path == tmp_path

    assert len(context.files) == 2

    assert "main.py" in context.analysis
    assert "helpers.py" in context.analysis

    assert context.dependencies["main.py"] == ["helpers.py"]

    assert context.cycles == []


def test_analyze_repository_stores_function_and_class_analysis(tmp_path):
    from repopilot.context import analyze_repository

    (tmp_path / "calculator.py").write_text(
        "def add(a, b):\n"
        "    return a + b\n\n"
        "class Calculator:\n"
        "    def multiply(self, a, b):\n"
        "        return a * b\n",
        encoding="utf-8",
    )

    context = analyze_repository(tmp_path)

    result = context.analysis["calculator.py"]

    assert result["functions"][0]["name"] == "add"
    assert result["functions"][0]["parameters"] == ["a", "b"]

    assert result["classes"][0]["name"] == "Calculator"
    assert result["classes"][0]["methods"][0]["name"] == "multiply"


def test_analyze_repository_detects_cycles(tmp_path):
    from repopilot.context import analyze_repository

    (tmp_path / "first.py").write_text(
        "from second import helper\n\n"
        "def main():\n"
        "    return helper()\n",
        encoding="utf-8",
    )

    (tmp_path / "second.py").write_text(
        "from first import main\n\n"
        "def helper():\n"
        "    return main()\n",
        encoding="utf-8",
    )

    context = analyze_repository(tmp_path)

    assert len(context.cycles) == 1

    cycle = context.cycles[0]

    assert cycle[0] == cycle[-1]
    assert set(cycle[:-1]) == {"first.py", "second.py"}


def test_analyze_repository_handles_syntax_errors(tmp_path):
    from repopilot.context import analyze_repository

    (tmp_path / "valid.py").write_text(
        "def hello():\n"
        "    return 'hello'\n",
        encoding="utf-8",
    )

    (tmp_path / "invalid.py").write_text(
        "def broken(\n"
        "    return 'error'\n",
        encoding="utf-8",
    )

    context = analyze_repository(tmp_path)

    assert "valid.py" in context.analysis
    assert "invalid.py" not in context.analysis

    assert len(context.errors) == 1
    assert context.errors[0]["file"] == "invalid.py"
    assert context.errors[0]["type"] == "SyntaxError"
