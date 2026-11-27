import os
from pathlib import Path

from repopilot.models import FileInfo


def scan_repository(project_path: str | Path) -> list[FileInfo]:
    """
    Scan a Python repository and return information about its Python files.

    Ignored directories:
        .venv, venv, .git, __pycache__
    """
    project = Path(project_path)

    if not project.exists():
        raise FileNotFoundError("Repository does not exist")

    if not project.is_dir():
        raise NotADirectoryError("Path is not a directory")

    ignored_dirs = {".venv", "venv", ".git", "__pycache__"}

    python_files = []

    for root, dirs, files in os.walk(project):
        dirs[:] = [
            directory
            for directory in dirs
            if directory not in ignored_dirs
        ]

        for file in files:
            if file.endswith(".py"):
                file_path = Path(root) / file

                file_info = FileInfo(
                    name=file_path.name,
                    path=file_path,
                    relative_path=file_path.relative_to(project),
                    extension=file_path.suffix,
                )

                python_files.append(file_info)

    return sorted(
        python_files,
        key=lambda file: file.relative_path.as_posix()
    )