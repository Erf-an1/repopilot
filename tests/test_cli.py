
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
