
from dataclasses import dataclass, field
from pathlib import Path

from repopilot.scanner import scan_repository
from repopilot.analyzer import analyze_python_file
from repopilot.graph import (
    build_dependency_graph,
    find_circular_dependencies,
)


@dataclass
class RepositoryContext:
    project_path: Path

    files: list = field(default_factory=list)
    analysis: dict = field(default_factory=dict)

    dependencies: dict[str, list[str]] = field(
        default_factory=dict
    )

    cycles: list[list[str]] = field(
        default_factory=list
    )

    errors: list[dict] = field(default_factory=list)


def analyze_repository(
    project_path: str | Path,
) -> RepositoryContext:
    project = Path(project_path)

    if not project.exists():
        raise FileNotFoundError("Repository does not exist")

    if not project.is_dir():
        raise NotADirectoryError("Path is not a directory")

    files = scan_repository(project)

    analysis = {}
    errors = []

    for file_info in files:
        relative_path = file_info.relative_path.as_posix()

        try:
            analysis[relative_path] = analyze_python_file(
                file_info.path
            )

        except SyntaxError as error:
            errors.append({
                "file": relative_path,
                "type": "SyntaxError",
                "message": error.msg,
                "line": error.lineno,
            })

    dependencies = build_dependency_graph(project)

    cycles = find_circular_dependencies(dependencies)

    return RepositoryContext(
        project_path=project,
        files=files,
        analysis=analysis,
        dependencies=dependencies,
        cycles=cycles,
        errors=errors,
    )
