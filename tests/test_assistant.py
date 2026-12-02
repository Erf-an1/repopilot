
from pathlib import Path

from repopilot.context import RepositoryContext
from repopilot.assistant import RepoPilotAssistant
from repopilot.providers.base import AIProvider
import pytest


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