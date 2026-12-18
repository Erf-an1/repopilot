from pathlib import Path

from repopilot.context import RepositoryContext
from repopilot.assistant import RepoPilotAssistant
from repopilot.providers.base import AIProvider
import pytest
from repopilot.code_proposal import CodeProposalResult


class RecordingProvider(AIProvider):
    def __init__(self):
        self.last_prompt = None

    def generate(self, prompt: str) -> str:
        self.last_prompt = prompt
        return f"Test response to: {prompt}"


def test_assistant_returns_ai_response(tmp_path: Path):
    provider = RecordingProvider()

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={},
    )

    assistant = RepoPilotAssistant(provider=provider)

    response = assistant.ask(
        context=context,
        user_request="Explain this repository",
    )

    assert isinstance(response, str)
    assert response != ""


def test_assistant_uses_provider(tmp_path: Path):
    provider = RecordingProvider()

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={},
    )

    assistant = RepoPilotAssistant(provider=provider)

    assistant.ask(
        context=context,
        user_request="Explain this repository",
    )

    assert provider.last_prompt is not None
    assert "Explain this repository" in provider.last_prompt


def test_assistant_selects_relevant_function_context(tmp_path: Path):
    source = '''def calculate_area(radius):
    return 3.14 * radius ** 2


def delete_user(user_id):
    return database.delete(user_id)
'''
    file_path = tmp_path / "geometry.py"
    file_path.write_text(source, encoding="utf-8")

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    },
                    {
                        "name": "delete_user",
                        "line": 5,
                        "end_line": 6,
                    },
                ],
                "classes": [],
            }
        },
    )

    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider=provider)

    assistant.ask(
        context=context,
        user_request="Explain calculate_area",
    )

    assert "calculate_area" in provider.last_prompt
    assert "3.14 * radius ** 2" in provider.last_prompt
    assert "delete_user" not in provider.last_prompt


def test_assistant_uses_repository_overview_for_general_request(
    tmp_path: Path,
):
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    }
                ],
                "classes": [],
            }
        },
    )

    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider=provider)

    assistant.ask(
        context=context,
        user_request="Explain this repository",
    )

    assert "Repository overview:" in provider.last_prompt
    assert "geometry.py" in provider.last_prompt
    assert "calculate_area" in provider.last_prompt


def test_assistant_selects_relevant_class_context(tmp_path: Path):
    source = '''class Circle:
    def area(self):
        return 3.14


class User:
    def delete(self):
        return "deleted"
'''
    file_path = tmp_path / "models.py"
    file_path.write_text(source, encoding="utf-8")

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "models.py": {
                "functions": [],
                "classes": [
                    {
                        "name": "Circle",
                        "line": 1,
                        "end_line": 3,
                        "methods": [
                            {
                                "name": "area",
                                "line": 2,
                                "end_line": 3,
                            }
                        ],
                        "classes": [],
                    },
                    {
                        "name": "User",
                        "line": 6,
                        "end_line": 8,
                        "methods": [
                            {
                                "name": "delete",
                                "line": 7,
                                "end_line": 8,
                            }
                        ],
                        "classes": [],
                    },
                ],
            }
        },
    )

    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider=provider)

    assistant.ask(
        context=context,
        user_request="Explain the Circle class",
    )

    assert "class Circle:" in provider.last_prompt
    assert "def area(self):" in provider.last_prompt
    assert "class User:" not in provider.last_prompt
    assert "def delete(self):" not in provider.last_prompt


def test_assistant_rejects_empty_request():
    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    with pytest.raises(ValueError, match="empty"):
        assistant.ask(
            context=RepositoryContext(project_path=Path(".")),
            user_request="   ",
        )

    assert provider.last_prompt is None


def test_assistant_rejects_none_request():
    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    with pytest.raises(ValueError, match="string"):
        assistant.ask(
            context=RepositoryContext(project_path=Path(".")),
            user_request=None,
        )

    assert provider.last_prompt is None


def test_assistant_rejects_non_string_request():
    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    with pytest.raises(ValueError, match="string"):
        assistant.ask(
            context=RepositoryContext(project_path=Path(".")),
            user_request=123,
        )

    assert provider.last_prompt is None

def test_assistant_selects_function_when_class_has_same_name(tmp_path):
    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    source = """def User():
    return "function"


class User:
    def delete(self):
        return "class"
"""

    project_file = tmp_path / "users.py"
    project_file.write_text(source, encoding="utf-8")

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "users.py": {
                "functions": [
                    {
                        "name": "User",
                        "line": 1,
                        "end_line": 2,
                        "parameters": [],
                        "calls": [],
                    }
                ],
                "classes": [
                    {
                        "name": "User",
                        "line": 5,
                        "end_line": 7,
                        "methods": [
                            {
                                "name": "delete",
                                "line": 6,
                                "end_line": 7,
                                "parameters": ["self"],
                                "calls": [],
                            }
                        ],
                        "classes": [],
                    }
                ],
            }
        },
    )

    assistant.ask(context, "Explain the function User")

    assert 'def User():' in provider.last_prompt
    assert 'class User:' not in provider.last_prompt


def test_assistant_does_not_use_overview_for_unknown_symbol(tmp_path):
    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                        "parameters": ["radius"],
                        "calls": [],
                    }
                ],
                "classes": [],
            }
        },
    )

    assistant.ask(context, "Explain the function calculate_salary")

    assert "calculate_salary" in provider.last_prompt
    assert "calculate_area" not in provider.last_prompt
    assert "Repository overview:" not in provider.last_prompt


def test_assistant_selects_multiple_symbols(tmp_path):
    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    (tmp_path / "geometry.py").write_text(
        "def calculate_area(radius):\n"
        "    return 3.14 * radius ** 2\n\n"
        "class Circle:\n"
        "    def area(self):\n"
        "        return calculate_area(2)\n",
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                        "parameters": ["radius"],
                        "calls": [],
                    }
                ],
                "classes": [
                    {
                        "name": "Circle",
                        "line": 4,
                        "end_line": 6,
                        "methods": [
                            {
                                "name": "area",
                                "line": 5,
                                "end_line": 6,
                                "parameters": ["self"],
                                "calls": ["calculate_area"],
                            }
                        ],
                        "classes": [],
                    }
                ],
            }
        },
    )

    assistant.ask(
        context,
        "Explain calculate_area and Circle",
    )

    assert "def calculate_area(radius):" in provider.last_prompt
    assert "class Circle:" in provider.last_prompt

def test_assistant_selects_method_from_specific_class(tmp_path):
    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    (tmp_path / "models.py").write_text(
        "class User:\n"
        "    def save(self):\n"
        "        return 'user'\n\n"
        "class Product:\n"
        "    def save(self):\n"
        "        return 'product'\n",
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "models.py": {
                "functions": [],
                "classes": [
                    {
                        "name": "User",
                        "line": 1,
                        "end_line": 3,
                        "methods": [
                            {
                                "name": "save",
                                "line": 2,
                                "end_line": 3,
                                "parameters": ["self"],
                                "calls": [],
                            }
                        ],
                        "classes": [],
                    },
                    {
                        "name": "Product",
                        "line": 5,
                        "end_line": 7,
                        "methods": [
                            {
                                "name": "save",
                                "line": 6,
                                "end_line": 7,
                                "parameters": ["self"],
                                "calls": [],
                            }
                        ],
                        "classes": [],
                    },
                ],
            }
        },
    )

    assistant.ask(context, "Explain User.save")

    assert "class User:" in provider.last_prompt
    assert "class Product:" not in provider.last_prompt
    assert "return 'product'" not in provider.last_prompt


def test_assistant_proposes_function_change(tmp_path):
    source = """def calculate_area(radius):
    return 3.14 * radius ** 2
"""

    (tmp_path / "geometry.py").write_text(
        source,
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    }
                ],
                "classes": [],
            }
        },
    )

    class ValidCodeProvider(AIProvider):
        def generate(self, prompt: str) -> str:
            return """def calculate_area(radius):
        if radius < 0:
            raise ValueError("Radius cannot be negative")
        return 3.14 * radius ** 2
    """


    provider = ValidCodeProvider()
    assistant = RepoPilotAssistant(provider)

    result = assistant.propose_change(
        context=context,
        target_name="calculate_area",
        user_request="Add input validation",
    )

    assert isinstance(result, CodeProposalResult)
    assert result.original_code == source.rstrip()
    assert result.modified_code != ""
    assert result.diff != ""


def test_assistant_proposes_class_change(tmp_path):
    source = """class Circle:
    def area(self):
        return 3.14
"""

    (tmp_path / "geometry.py").write_text(
        source,
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [],
                "classes": [
                    {
                        "name": "Circle",
                        "line": 1,
                        "end_line": 3,
                        "methods": [
                            {
                                "name": "area",
                                "line": 2,
                                "end_line": 3,
                            }
                        ],
                        "classes": [],
                    }
                ],
            }
        },
    )

    class ValidCodeProvider(AIProvider):
        def generate(self, prompt: str) -> str:
            return """class Circle:
    def area(self):
        return 3.14

    def circumference(self, radius):
        return 2 * 3.14 * radius
"""

    assistant = RepoPilotAssistant(ValidCodeProvider())

    result = assistant.propose_change(
        context=context,
        target_name="Circle",
        user_request="Add a circumference method",
    )

    assert result.original_code == source.rstrip()
    assert "circumference" in result.modified_code
    assert "circumference" in result.diff


def test_assistant_rejects_missing_target(tmp_path):
    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [],
                "classes": [],
            }
        },
    )

    with pytest.raises(ValueError, match="was not found"):
        assistant.propose_change(
            context=context,
            target_name="calculate_area",
            user_request="Add input validation",
        )

    assert provider.last_prompt is None


def test_assistant_rejects_ambiguous_target(tmp_path):
    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    (tmp_path / "circle.py").write_text(
        "def calculate_area(radius):\n"
        "    return 3.14 * radius ** 2\n",
        encoding="utf-8",
    )

    (tmp_path / "rectangle.py").write_text(
        "def calculate_area(width, height):\n"
        "    return width * height\n",
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "circle.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    }
                ],
                "classes": [],
            },
            "rectangle.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    }
                ],
                "classes": [],
            },
        },
    )

    with pytest.raises(ValueError, match="ambiguous"):
        assistant.propose_change(
            context=context,
            target_name="calculate_area",
            user_request="Add input validation",
        )

    assert provider.last_prompt is None


def test_assistant_does_not_modify_original_file(tmp_path):
    original_code = (
        "def calculate_area(radius):\n"
        "    return 3.14 * radius ** 2\n"
    )

    source_file = tmp_path / "geometry.py"
    source_file.write_text(original_code, encoding="utf-8")

    class ValidCodeProvider:
        def generate(self, prompt):
            return (
                "def calculate_area(radius):\n"
                "    if radius < 0:\n"
                "        raise ValueError('Radius cannot be negative')\n"
                "    return 3.14 * radius ** 2\n"
            )

    assistant = RepoPilotAssistant(ValidCodeProvider())

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    }
                ],
                "classes": [],
            }
        },
    )

    result = assistant.propose_change(
        context=context,
        target_name="calculate_area",
        user_request="Add input validation",
    )

    assert result.diff
    assert result.original_code.replace("\r\n", "\n").rstrip("\n") == original_code.rstrip("\n")

def test_assistant_proposes_change_from_natural_language_request(tmp_path):
    original_code = (
        "def calculate_area(radius):\n"
        "    return 3.14 * radius ** 2\n"
    )

    source_file = tmp_path / "geometry.py"
    source_file.write_text(original_code, encoding="utf-8")

    class ValidCodeProvider:
        def generate(self, prompt):
            return (
                "def calculate_area(radius):\n"
                "    if radius < 0:\n"
                "        raise ValueError('Radius cannot be negative')\n"
                "    return 3.14 * radius ** 2\n"
            )

    assistant = RepoPilotAssistant(ValidCodeProvider())

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    }
                ],
                "classes": [],
            }
        },
    )

    result = assistant.propose_change_from_request(
        context=context,
        user_request="Add input validation to calculate_area",
    )

    assert result.original_code.replace("\r\n", "\n").rstrip("\n") == original_code.rstrip("\n")
    assert "ValueError" in result.modified_code
    assert result.diff
    assert source_file.read_text(encoding="utf-8") == original_code


def test_assistant_rejects_ambiguous_natural_language_request(tmp_path):
    from repopilot.providers.base import AIProvider

    class RecordingProvider(AIProvider):
        def __init__(self):
            self.last_prompt = None

        def generate(self, prompt):
            self.last_prompt = prompt
            return ""

    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "circle.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    }
                ],
                "classes": [],
            },
            "rectangle.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    }
                ],
                "classes": [],
            },
        },
    )

    with pytest.raises(ValueError, match="unique target"):
        assistant.propose_change_from_request(
            context=context,
            user_request="Add validation to calculate_area",
        )

    assert provider.last_prompt is None


def test_assistant_includes_cross_file_dependencies(tmp_path):
    from repopilot.context import RepositoryContext
    from repopilot.assistant import RepoPilotAssistant

    main_file = tmp_path / "main.py"
    helper_file = tmp_path / "helpers.py"

    main_file.write_text(
        "from helpers import validate_price as check_price\n"
        "\n"
        "def calculate_total(price):\n"
        "    check_price(price)\n",
        encoding="utf-8",
    )

    helper_file.write_text(
        "def validate_price(price):\n"
        "    if price < 0:\n"
        "        raise ValueError('Invalid price')\n",
        encoding="utf-8",
    )

    class RecordingProvider:
        def __init__(self):
            self.last_prompt = None

        def generate(self, prompt):
            self.last_prompt = prompt
            return "Analysis completed."

    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "main.py": {
                "functions": [
                    {
                        "name": "calculate_total",
                        "line": 3,
                        "end_line": 4,
                        "calls": ["check_price"],
                    }
                ],
                "classes": [],
            },
            "helpers.py": {
                "functions": [
                    {
                        "name": "validate_price",
                        "line": 1,
                        "end_line": 3,
                        "calls": [],
                    }
                ],
                "classes": [],
            },
        },
        dependencies={
            "main.py": ["helpers.py"],
            "helpers.py": [],
        },
    )

    assistant.ask(
        context=context,
        user_request="Explain calculate_total",
    )

    assert provider.last_prompt is not None
    assert "calculate_total" in provider.last_prompt
    assert "validate_price" in provider.last_prompt
    assert "Invalid price" in provider.last_prompt



def test_assistant_includes_transitive_dependencies(tmp_path):
    from repopilot.context import RepositoryContext
    from repopilot.assistant import RepoPilotAssistant

    main_file = tmp_path / "main.py"
    validation_file = tmp_path / "validation.py"
    normalization_file = tmp_path / "normalization.py"

    main_file.write_text(
        "from validation import validate_price\n"
        "\n"
        "def calculate_total(price):\n"
        "    validate_price(price)\n",
        encoding="utf-8",
    )

    validation_file.write_text(
        "from normalization import normalize_price\n"
        "\n"
        "def validate_price(price):\n"
        "    normalize_price(price)\n",
        encoding="utf-8",
    )

    normalization_file.write_text(
        "def normalize_price(price):\n"
        "    return round(price, 2)\n",
        encoding="utf-8",
    )

    class RecordingProvider:
        def __init__(self):
            self.last_prompt = None

        def generate(self, prompt):
            self.last_prompt = prompt
            return "Analysis completed."

    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "main.py": {
                "functions": [
                    {
                        "name": "calculate_total",
                        "line": 3,
                        "end_line": 4,
                        "calls": ["validate_price"],
                    }
                ],
                "classes": [],
            },
            "validation.py": {
                "functions": [
                    {
                        "name": "validate_price",
                        "line": 3,
                        "end_line": 4,
                        "calls": ["normalize_price"],
                    }
                ],
                "classes": [],
            },
            "normalization.py": {
                "functions": [
                    {
                        "name": "normalize_price",
                        "line": 1,
                        "end_line": 2,
                        "calls": [],
                    }
                ],
                "classes": [],
            },
        },
        dependencies={
            "main.py": ["validation.py"],
            "validation.py": ["normalization.py"],
            "normalization.py": [],
        },
    )

    assistant.ask(
        context=context,
        user_request="Explain calculate_total",
    )

    assert provider.last_prompt is not None
    assert "calculate_total" in provider.last_prompt
    assert "validate_price" in provider.last_prompt
    assert "normalize_price" in provider.last_prompt
    assert "round(price, 2)" in provider.last_prompt



def _create_pending_change_test_setup(tmp_path):
    original_code = (
        "def calculate_area(radius):\n"
        "    return 3.14 * radius ** 2\n"
    )

    source_file = tmp_path / "geometry.py"
    source_file.write_text(original_code, encoding="utf-8")

    class ValidCodeProvider(AIProvider):
        def generate(self, prompt: str) -> str:
            return (
                "def calculate_area(radius):\n"
                "    if radius < 0:\n"
                "        raise ValueError('Radius cannot be negative')\n"
                "    return 3.14 * radius ** 2"
            )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    }
                ],
                "classes": [],
            }
        },
    )

    assistant = RepoPilotAssistant(ValidCodeProvider())

    return assistant, context, source_file, original_code


def test_assistant_apply_pending_change(tmp_path):
    assistant, context, source_file, original_code = (
        _create_pending_change_test_setup(tmp_path)
    )

    assistant.propose_change_from_request(
        context,
        "Add validation to calculate_area",
    )

    assert source_file.read_text(encoding="utf-8") == original_code
    assert assistant.pending_change is not None

    applied_path = assistant.apply_pending_change(context)

    updated_code = source_file.read_text(encoding="utf-8")

    assert applied_path == "geometry.py"
    assert "raise ValueError" in updated_code
    assert assistant.pending_change is None


def test_assistant_reject_pending_change(tmp_path):
    assistant, context, source_file, original_code = (
        _create_pending_change_test_setup(tmp_path)
    )

    assistant.propose_change_from_request(
        context,
        "Add validation to calculate_area",
    )

    assistant.reject_pending_change()

    assert source_file.read_text(encoding="utf-8") == original_code
    assert assistant.pending_change is None


def test_assistant_rejects_second_pending_proposal(tmp_path):
    assistant, context, _, _ = _create_pending_change_test_setup(tmp_path)

    assistant.propose_change_from_request(
        context,
        "Add validation to calculate_area",
    )

    with pytest.raises(ValueError, match="pending change"):
        assistant.propose_change_from_request(
            context,
            "Add another validation to calculate_area",
        )


def test_assistant_rejects_stale_file_when_applying(tmp_path):
    assistant, context, source_file, _ = (
        _create_pending_change_test_setup(tmp_path)
    )

    assistant.propose_change_from_request(
        context,
        "Add validation to calculate_area",
    )

    changed_content = (
        "def calculate_area(radius):\n"
        "    return radius * radius\n"
    )
    source_file.write_text(changed_content, encoding="utf-8")

    with pytest.raises(
        RuntimeError,
        match="File has changed since the proposal was created",
    ):
        assistant.apply_pending_change(context)

    assert source_file.read_text(encoding="utf-8") == changed_content
    assert assistant.pending_change is not None


def test_assistant_refreshes_context_after_applying_change(tmp_path):
    assistant, context, source_file, _ = (
        _create_pending_change_test_setup(tmp_path)
    )

    assistant.propose_change_from_request(
        context,
        "Add validation to calculate_area",
    )

    assistant.apply_pending_change(context)

    function = context.analysis["geometry.py"]["functions"][0]

    assert function["name"] == "calculate_area"
    assert function["end_line"] == 4


def test_assistant_includes_direct_callers_in_context(tmp_path):
    source = (
        "def calculate_area(radius):\n"
        "    return 3.14 * radius ** 2\n"
        "\n"
        "class Circle:\n"
        "    def area(self):\n"
        "        return calculate_area(2)\n"
    )

    (tmp_path / "geometry.py").write_text(
        source,
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                        "parameters": ["radius"],
                        "calls": [],
                    }
                ],
                "classes": [
                    {
                        "name": "Circle",
                        "line": 4,
                        "end_line": 6,
                        "methods": [
                            {
                                "name": "area",
                                "line": 5,
                                "end_line": 6,
                                "parameters": ["self"],
                                "calls": ["calculate_area"],
                            }
                        ],
                        "classes": [],
                    }
                ],
            }
        },
    )

    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    assistant.ask(
        context,
        "Which functions and methods directly call calculate_area?",
    )

    assert "Direct caller of: calculate_area" in provider.last_prompt
    assert "Class: Circle" in provider.last_prompt
    assert "Method: area" in provider.last_prompt
    assert "return calculate_area(2)" in provider.last_prompt


def test_assistant_does_not_include_callers_for_normal_request(tmp_path):
    source = (
        "def calculate_area(radius):\n"
        "    return 3.14 * radius ** 2\n"
        "\n"
        "class Circle:\n"
        "    def area(self):\n"
        "        return calculate_area(2)\n"
    )

    (tmp_path / "geometry.py").write_text(
        source,
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                        "parameters": ["radius"],
                        "calls": [],
                    }
                ],
                "classes": [
                    {
                        "name": "Circle",
                        "line": 4,
                        "end_line": 6,
                        "methods": [
                            {
                                "name": "area",
                                "line": 5,
                                "end_line": 6,
                                "parameters": ["self"],
                                "calls": ["calculate_area"],
                            }
                        ],
                        "classes": [],
                    }
                ],
            }
        },
    )

    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    assistant.ask(
        context,
        "Explain calculate_area",
    )

    assert "calculate_area" in provider.last_prompt
    assert "3.14 * radius ** 2" in provider.last_prompt
    assert "Direct caller of:" not in provider.last_prompt
    assert "return calculate_area(2)" not in provider.last_prompt


@pytest.mark.parametrize(
    "user_request",
    [
        "Explain calculate_area in sample_project.py",
        "Explain this function, e.g. calculate_area",
    ],
)
def test_assistant_handles_dots_in_normal_requests(
    tmp_path,
    user_request,
):
    source = (
        "def calculate_area(radius):\n"
        "    return radius * radius\n"
    )

    (tmp_path / "sample_project.py").write_text(
        source,
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "sample_project.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    }
                ],
                "classes": [],
            }
        },
    )

    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    assistant.ask(context, user_request)

    assert "def calculate_area(radius):" in provider.last_prompt
    assert "return radius * radius" in provider.last_prompt
    assert "Requested method" not in provider.last_prompt

@pytest.mark.parametrize(
    ("user_request", "error_message"),
    [
        (None, "string"),
        (123, "string"),
        ("   ", "empty"),
    ],
)
def test_assistant_rejects_invalid_natural_language_change_request(
    tmp_path,
    user_request,
    error_message,
):
    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)
    context = RepositoryContext(
        project_path=tmp_path,
        analysis={},
    )

    with pytest.raises(ValueError, match=error_message):
        assistant.propose_change_from_request(
            context=context,
            user_request=user_request,
        )

    assert provider.last_prompt is None
    assert assistant.pending_change is None


def test_assistant_rejects_applying_change_to_different_repository(tmp_path):
    repo_a = tmp_path / "repo_a"
    repo_b = tmp_path / "repo_b"
    repo_a.mkdir()
    repo_b.mkdir()

    assistant, context_a, _, original_code = (
        _create_pending_change_test_setup(repo_a)
    )

    source_b = repo_b / "geometry.py"
    source_b.write_text(original_code, encoding="utf-8")

    context_b = RepositoryContext(
        project_path=repo_b,
        analysis=context_a.analysis,
    )

    assistant.propose_change_from_request(
        context_a,
        "Add validation to calculate_area",
    )

    with pytest.raises(ValueError, match="different repository"):
        assistant.apply_pending_change(context_b)

    assert source_b.read_text(encoding="utf-8") == original_code
    assert assistant.pending_change is not None


def test_change_includes_requested_functions_from_other_files(tmp_path):
    files = {
        "main.py": (
            "def greet(name):\n"
            "    print('Hello')\n"
        ),
        "add.py": (
            "def add(a, b):\n"
            "    return a + b\n"
        ),
        "mult.py": (
            "def mult(a, b):\n"
            "    return a * b\n"
        ),
        "subtract/sub.py": (
            "def sub(a, b):\n"
            "    return a - b\n"
        ),
        "subtract/devide/devide.py": (
            "def devide(a, b):\n"
            "    return a / b\n"
        ),
    }

    for filename, source in files.items():
        file_path = tmp_path / filename
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(source, encoding="utf-8")

    analysis = {
        "main.py": {
            "functions": [
                {"name": "greet", "line": 1, "end_line": 2}
            ],
            "classes": [],
        },
        "add.py": {
            "functions": [
                {"name": "add", "line": 1, "end_line": 2}
            ],
            "classes": [],
        },
        "mult.py": {
            "functions": [
                {"name": "mult", "line": 1, "end_line": 2}
            ],
            "classes": [],
        },
        "subtract/sub.py": {
            "functions": [
                {"name": "sub", "line": 1, "end_line": 2}
            ],
            "classes": [],
        },
        "subtract/devide/devide.py": {
            "functions": [
                {"name": "devide", "line": 1, "end_line": 2}
            ],
            "classes": [],
        },
    }

    context = RepositoryContext(
        project_path=tmp_path,
        analysis=analysis,
    )

    class ValidProvider(AIProvider):
        def __init__(self):
            self.prompts = []

        def generate(self, prompt):
            self.prompts.append(prompt)
            if "Available function candidates" in prompt:
                return '{"selected_ids": ["F0001", "F0002", "F0003", "F0004"]}'
            return (
                "def greet(name):\n"
                "    print(add(1, 2))\n"
            )

    provider = ValidProvider()
    assistant = RepoPilotAssistant(provider)

    assistant.propose_change_from_request(
        context,
        (
            "Modify greet in main.py to display a menu with "
            "add, subtract, multiply and devide options, "
            "using the existing arithmetic functions."
        ),
    )

    assert len(provider.prompts) == 2
    selection_prompt, generation_prompt = provider.prompts

    for function_name in ("add", "mult", "sub", "devide"):
        assert f'"name": "{function_name}"' in selection_prompt
        assert f"def {function_name}(" in selection_prompt
        assert f"def {function_name}(" in generation_prompt

    assert '"name": "greet"' not in selection_prompt
    assert "Existing function: greet" not in generation_prompt


def test_supporting_function_selection_ignores_invalid_model_response():
    class InvalidProvider(AIProvider):
        def generate(self, prompt):
            return "not valid JSON"

    assistant = RepoPilotAssistant(InvalidProvider())
    candidates = [{
        "id": "F0001",
        "name": "calculate_total",
        "file": "orders.py",
        "metadata": {
            "parameters": ["items"],
            "calls": [],
        },
    }]

    assert assistant._select_relevant_supporting_functions(
        "Calculate the order total",
        candidates,
    ) == []


def test_supporting_function_selection_rejects_unknown_ids():
    class UnknownIdProvider(AIProvider):
        def generate(self, prompt):
            return '{"selected_ids": ["F0001", "F9999"]}'

    assistant = RepoPilotAssistant(UnknownIdProvider())
    candidates = [{
        "id": "F0001",
        "name": "calculate_total",
        "file": "orders.py",
        "metadata": {
            "parameters": ["items"],
            "calls": [],
        },
    }]

    selected = assistant._select_relevant_supporting_functions(
        "Calculate the order total",
        candidates,
    )

    assert [candidate["id"] for candidate in selected] == ["F0001"]



def test_supporting_selection_prompt_has_no_positionally_anchoring_example():
    class RecordingProvider(AIProvider):
        def __init__(self):
            self.prompt = ""

        def generate(self, prompt):
            self.prompt = prompt
            return '{"selected_ids": ["F0001"]}'

    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)
    candidates = [
        {
            "id": "F0001",
            "name": "first_helper",
            "file": "first.py",
            "metadata": {"parameters": [], "calls": []},
            "code": "def first_helper():\\n    return 1",
        }
    ]

    assistant._select_relevant_supporting_functions(
        "Use first_helper",
        candidates,
    )

    assert '{{"selected_ids": ["F0001", "F0002"]}}' not in provider.prompt
    assert 'Return one JSON object with this structure:' in provider.prompt


def test_supporting_selection_parses_json_inside_markdown_fence():
    class FencedProvider(AIProvider):
        def generate(self, prompt):
            return '```json\\n{"selected_ids": ["F0001"]}\\n```'

    assistant = RepoPilotAssistant(FencedProvider())
    candidates = [
        {
            "id": "F0001",
            "name": "calculate_total",
            "file": "orders.py",
            "metadata": {"parameters": [], "calls": []},
        }
    ]

    selected = assistant._select_relevant_supporting_functions(
        "Calculate the total",
        candidates,
    )

    assert [item["name"] for item in selected] == ["calculate_total"]


def test_supporting_selection_always_includes_exactly_named_helpers():
    class PartialProvider(AIProvider):
        def generate(self, prompt):
            return '{"selected_ids": ["F0001"]}'

    assistant = RepoPilotAssistant(PartialProvider())
    candidates = [
        {
            "id": f"F000{i}",
            "name": name,
            "file": f"{name}.py",
            "metadata": {"parameters": [], "calls": []},
        }
        for i, name in enumerate(("add", "mult", "sub", "devide"), start=1)
    ]

    selected = assistant._select_relevant_supporting_functions(
        "Use add and devide",
        candidates,
    )

    assert {item["name"] for item in selected} == {"add", "devide"}


def test_assistant_rejects_target_moved_after_analysis(tmp_path):
    source_file = tmp_path / "geometry.py"

    # Initial file state when repository analysis is performed.
    source_file.write_text(
        "def calculate_area(radius):\n"
        "    return 3.14 * radius ** 2\n"
        "\n"
        "def calculate_diameter(radius):\n"
        "    return 2 * radius\n",
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "geometry.py": {
                "functions": [
                    {
                        "name": "calculate_area",
                        "line": 1,
                        "end_line": 2,
                    },
                    {
                        "name": "calculate_diameter",
                        "line": 4,
                        "end_line": 5,
                    },
                ],
                "classes": [],
            }
        },
    )

    class RecordingProvider(AIProvider):
        def generate(self, prompt):
            if "Available function candidates" in prompt:
                return '{"selected_ids": []}'

            return (
                "def calculate_diameter(radius):\n"
                "    if radius < 0:\n"
                "        raise ValueError('Invalid radius')\n"
                "    return 2 * radius"
            )

    provider = RecordingProvider()
    assistant = RepoPilotAssistant(provider)

    # Move calculate_area below calculate_diameter after analysis.
    source_file.write_text(
        "def calculate_diameter(radius):\n"
        "    return 2 * radius\n"
        "\n"
        "def calculate_area(radius):\n"
        "    return 3.14 * radius ** 2\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="target"):
        assistant.propose_change_from_request(
            context=context,
            user_request="Add validation to calculate_area",
        )

    assert assistant.pending_change is None
