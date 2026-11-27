import pytest
from repopilot.scanner import scan_repository
from repopilot.models import FileInfo
from pathlib import Path


def test_scan_repository_finds_python_files(tmp_path):
    (tmp_path / "main.py").touch()
    (tmp_path / "README.md").touch()

    app_dir = tmp_path / "app"
    app_dir.mkdir()

    (app_dir / "server.py").touch()

    result = scan_repository(tmp_path)

    assert len(result) == 2
    assert all(isinstance(file, FileInfo) for file in result)

    result_paths = {
        file.relative_path.as_posix()
        for file in result
    }

    assert result_paths == {"main.py", "app/server.py"}


def test_scan_repository_raises_error_for_missing_path(tmp_path):
    missing_path = tmp_path / "does_not_exist"

    with pytest.raises(FileNotFoundError):
        scan_repository(missing_path)


def test_scan_repository_raises_error_for_file_path(tmp_path):
    file_path = tmp_path / "example.py"
    file_path.touch()

    with pytest.raises(NotADirectoryError):
        scan_repository(file_path)


def test_scan_repository_ignores_unnecessary_directories(tmp_path):
    (tmp_path / "main.py").touch()

    ignored_dirs = [".venv", "venv", ".git", "__pycache__"]

    for directory in ignored_dirs:
        folder = tmp_path / directory
        folder.mkdir()
        (folder / "hidden.py").touch()

    result = scan_repository(tmp_path)

    assert len(result) == 1
    assert result[0].name == "main.py"


def test_scan_repository_returns_correct_file_info(tmp_path):
    app_dir = tmp_path / "app"
    app_dir.mkdir()

    file_path = app_dir / "server.py"
    file_path.touch()

    result = scan_repository(tmp_path)

    file_info = result[0]

    assert file_info.name == "server.py"
    assert file_info.path == file_path
    assert file_info.relative_path == Path("app/server.py")
    assert file_info.extension == ".py"


def test_scan_repository_returns_sorted_files(tmp_path):
    (tmp_path / "zebra.py").touch()
    (tmp_path / "apple.py").touch()

    app_dir = tmp_path / "app"
    app_dir.mkdir()
    (app_dir / "server.py").touch()

    result = scan_repository(tmp_path)

    result_paths = [
        file.relative_path.as_posix()
        for file in result
    ]

    assert result_paths == [
        "app/server.py",
        "apple.py",
        "zebra.py",
    ]


def test_scan_repository_returns_empty_list_for_empty_repository(tmp_path):
    result = scan_repository(tmp_path)

    assert result == []