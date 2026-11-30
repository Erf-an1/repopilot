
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
