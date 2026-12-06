
from pathlib import Path

from repopilot.__main__ import main


def test_main_generates_repository_report(tmp_path, capsys):
    (tmp_path / "main.py").write_text(
        "def hello():\n"
        "    return 'hello'\n",
        encoding="utf-8",
    )

    main([str(tmp_path)])

    captured = capsys.readouterr()

    assert "RepoPilot Analysis Report" in captured.out
    assert tmp_path.name in captured.out
    assert "Python files: 1" in captured.out
    assert "Functions: 1" in captured.out


def test_main_handles_nonexistent_path(capsys):
    main(["nonexistent_project"])

    captured = capsys.readouterr()

    assert "Error:" in captured.out
    assert "does not exist" in captured.out


def test_main_handles_file_instead_of_directory(tmp_path, capsys):
    file_path = tmp_path / "example.py"
    file_path.write_text("print('hello')", encoding="utf-8")

    main([str(file_path)])

    captured = capsys.readouterr()

    assert "Error:" in captured.out
    assert "directory" in captured.out


def test_main_returns_zero_on_success(tmp_path):
    (tmp_path / "main.py").write_text(
        "def hello():\n"
        "    return 'hello'\n",
        encoding="utf-8",
    )

    result = main([str(tmp_path)])

    assert result == 0


def test_main_returns_one_on_error():
    result = main(["nonexistent_project"])

    assert result == 1


def test_main_displays_progress_messages(tmp_path, capsys):
    (tmp_path / "main.py").write_text(
        "def hello():\n"
        "    return 'hello'\n",
        encoding="utf-8",
    )

    main([str(tmp_path)])

    captured = capsys.readouterr()

    assert "Analyzing repository..." in captured.out
    assert "Analysis completed successfully." in captured.out


def test_main_starts_interactive_assistant(
    tmp_path,
    capsys,
    monkeypatch,
):
    from repopilot import __main__ as cli

    class FakeAssistant:
        def __init__(self, provider):
            self.provider = provider

        def ask(self, context, request):
            return f"AI response to: {request}"

    monkeypatch.setattr(
        cli,
        "get_provider",
        lambda name: name,
        raising=False,
    )

    monkeypatch.setattr(
        cli,
        "RepoPilotAssistant",
        FakeAssistant,
        raising=False,
    )

    inputs = iter([
        "Explain hello",
        "exit",
    ])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(inputs),
    )

    result = cli.main([
        str(tmp_path),
        "--provider",
        "mock",
        "--chat",
    ])

    captured = capsys.readouterr()

    assert result == 0
    assert "RepoPilot Assistant" in captured.out
    assert "AI response to: Explain hello" in captured.out
    assert "Goodbye!" in captured.out


def test_main_uses_selected_provider(
    tmp_path,
    monkeypatch,
):
    from repopilot import __main__ as cli

    selected_providers = []

    class FakeAssistant:
        def __init__(self, provider):
            pass

        def ask(self, context, request):
            return "Response"

    def fake_get_provider(name):
        selected_providers.append(name)
        return name

    monkeypatch.setattr(
        cli,
        "get_provider",
        fake_get_provider,
        raising=False,
    )

    monkeypatch.setattr(
        cli,
        "RepoPilotAssistant",
        FakeAssistant,
        raising=False,
    )

    inputs = iter(["exit"])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(inputs),
    )

    cli.main([
        str(tmp_path),
        "--provider",
        "lm_studio",
        "--chat",
    ])

    assert selected_providers == ["lm_studio"]



def test_interactive_chat_generates_change_proposal(
    tmp_path,
    capsys,
    monkeypatch,
):
    from types import SimpleNamespace
    from repopilot import __main__ as cli

    (tmp_path / "main.py").write_text(
        "def hello():\n"
        "    return 'hello'\n",
        encoding="utf-8",
    )

    class FakeAssistant:
        def __init__(self, provider):
            pass

        def propose_change_from_request(self, context, request):
            assert request == "Improve the hello function"

            return SimpleNamespace(
                diff="--- original\n+++ proposed\n-return 'hello'\n+return 'Hello World'"
            )

    monkeypatch.setattr(
        cli,
        "get_provider",
        lambda name: name,
    )

    monkeypatch.setattr(
        cli,
        "RepoPilotAssistant",
        FakeAssistant,
    )

    inputs = iter([
        "/change Improve the hello function",
        "exit",
    ])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(inputs),
    )

    result = cli.main([
        str(tmp_path),
        "--provider",
        "mock",
        "--chat",
    ])

    captured = capsys.readouterr()

    assert result == 0
    assert "Proposed changes:" in captured.out
    assert "return 'Hello World'" in captured.out
    assert "Original files were not modified." in captured.out



def test_interactive_chat_displays_help(
    tmp_path,
    capsys,
    monkeypatch,
):
    from repopilot import __main__ as cli

    (tmp_path / "main.py").write_text(
        "def hello():\n    return 'hello'\n",
        encoding="utf-8",
    )

    class FakeAssistant:
        def __init__(self, provider):
            pass

    monkeypatch.setattr(cli, "get_provider", lambda name: name)
    monkeypatch.setattr(cli, "RepoPilotAssistant", FakeAssistant)

    inputs = iter(["/help", "exit"])
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(inputs),
    )

    cli.main([str(tmp_path), "--chat"])

    captured = capsys.readouterr()

    assert "/change <request>" in captured.out
    assert "/ask <request>" in captured.out
    assert "/apply" in captured.out
    assert "/reject" in captured.out


def test_interactive_chat_rejects_pending_change(
    tmp_path,
    capsys,
    monkeypatch,
):
    from repopilot import __main__ as cli

    (tmp_path / "main.py").write_text(
        "def hello():\n    return 'hello'\n",
        encoding="utf-8",
    )

    class FakeAssistant:
        def __init__(self, provider):
            self.rejected = False

        def reject_pending_change(self):
            self.rejected = True

    assistants = []

    def create_assistant(provider):
        assistant = FakeAssistant(provider)
        assistants.append(assistant)
        return assistant

    monkeypatch.setattr(cli, "get_provider", lambda name: name)
    monkeypatch.setattr(cli, "RepoPilotAssistant", create_assistant)

    inputs = iter(["/reject", "exit"])
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(inputs),
    )

    cli.main([str(tmp_path), "--chat"])

    captured = capsys.readouterr()

    assert assistants[0].rejected is True
    assert "Pending change rejected." in captured.out


def test_interactive_chat_applies_pending_change(
    tmp_path,
    capsys,
    monkeypatch,
):
    from repopilot import __main__ as cli

    (tmp_path / "main.py").write_text(
        "def hello():\n    return 'hello'\n",
        encoding="utf-8",
    )

    class FakeAssistant:
        def __init__(self, provider):
            self.context = None

        def apply_pending_change(self, context):
            self.context = context
            return "main.py"

    assistants = []

    def create_assistant(provider):
        assistant = FakeAssistant(provider)
        assistants.append(assistant)
        return assistant

    monkeypatch.setattr(cli, "get_provider", lambda name: name)
    monkeypatch.setattr(cli, "RepoPilotAssistant", create_assistant)

    inputs = iter(["/apply", "exit"])
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(inputs),
    )

    cli.main([str(tmp_path), "--chat"])

    captured = capsys.readouterr()

    assert assistants[0].context is not None
    assert "Changes applied successfully to: main.py" in captured.out


def test_interactive_chat_handles_assistant_error(
    tmp_path,
    capsys,
    monkeypatch,
):
    from repopilot import __main__ as cli

    (tmp_path / "main.py").write_text(
        "def hello():\n    return 'hello'\n",
        encoding="utf-8",
    )

    class FakeAssistant:
        def __init__(self, provider):
            pass

        def ask(self, context, request):
            raise RuntimeError("Simulated assistant error")

    monkeypatch.setattr(cli, "get_provider", lambda name: name)
    monkeypatch.setattr(cli, "RepoPilotAssistant", FakeAssistant)

    inputs = iter(["Explain hello", "exit"])
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(inputs),
    )

    result = cli.main([str(tmp_path), "--chat"])

    captured = capsys.readouterr()

    assert result == 0
    assert "Error: Simulated assistant error" in captured.out
    assert "Goodbye!" in captured.out


def test_interactive_chat_treats_similar_command_names_as_normal_requests(
    tmp_path,
    monkeypatch,
):
    from repopilot import __main__ as cli

    (tmp_path / "main.py").write_text(
        "def hello():\n    return 'hello'\n",
        encoding="utf-8",
    )

    class FakeAssistant:
        def __init__(self, provider):
            self.requests = []

        def ask(self, context, request):
            self.requests.append(request)
            return "Normal response"

    assistants = []

    def create_assistant(provider):
        assistant = FakeAssistant(provider)
        assistants.append(assistant)
        return assistant

    monkeypatch.setattr(cli, "get_provider", lambda name: name)
    monkeypatch.setattr(cli, "RepoPilotAssistant", create_assistant)

    inputs = iter(["/changes", "/asking", "exit"])
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(inputs),
    )

    cli.main([str(tmp_path), "--chat"])

    assert assistants[0].requests == ["/changes", "/asking"]
    