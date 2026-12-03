
from pathlib import Path

from repopilot.context import RepositoryContext
from repopilot.resolver import resolve_project_imports


def extract_code(
    file_path: str | Path,
    start_line: int,
    end_line: int,
) -> str:
    if start_line < 1:
        raise ValueError("start_line must be greater than or equal to 1")

    if end_line < start_line:
        raise ValueError("end_line must be greater than or equal to start_line")

    path = Path(file_path)
    lines = path.read_text(encoding="utf-8").splitlines()

    if end_line > len(lines):
        raise ValueError("end_line exceeds the number of lines in the file")

    return "\n".join(lines[start_line - 1:end_line])


def _find_in_classes(
    classes: list[dict],
    function_name: str,
) -> dict | None:
    for class_info in classes:
        for method in class_info.get("methods", []):
            if method["name"] == function_name:
                return method

        result = _find_in_classes(
            class_info.get("classes", []),
            function_name,
        )

        if result is not None:
            return result

    return None


def _find_all_in_classes(
    classes: list[dict],
    function_name: str,
) -> list[dict]:
    results = []

    for class_info in classes:
        for method in class_info.get("methods", []):
            if method["name"] == function_name:
                results.append(method)

        results.extend(
            _find_all_in_classes(
                class_info.get("classes", []),
                function_name,
            )
        )

    return results


def find_function(
    analysis: dict,
    function_name: str,
) -> dict | None:
    for function in analysis.get("functions", []):
        if function["name"] == function_name:
            return function

    return _find_in_classes(
        analysis.get("classes", []),
        function_name,
    )


def _find_classes(
    classes: list[dict],
    class_name: str,
) -> list[dict]:
    results = []

    for class_info in classes:
        if class_info["name"] == class_name:
            results.append(class_info)

        results.extend(
            _find_classes(
                class_info.get("classes", []),
                class_name,
            )
        )

    return results


def select_function(
    context: RepositoryContext,
    function_name: str,
) -> list[dict]:
    results = []

    for relative_path, analysis in context.analysis.items():
        functions = [
            function
            for function in analysis.get("functions", [])
            if function["name"] == function_name
        ]

        functions.extend(
            _find_all_in_classes(
                analysis.get("classes", []),
                function_name,
            )
        )

        file_path = context.project_path / relative_path

        for function in functions:
            code = extract_code(
                file_path,
                function["line"],
                function["end_line"],
            )

            results.append({
                "file": relative_path,
                "function": function,
                "code": code,
            })

    return results


def select_class(
    context: RepositoryContext,
    class_name: str,
) -> list[dict]:
    results = []

    for relative_path, analysis in context.analysis.items():
        classes = _find_classes(
            analysis.get("classes", []),
            class_name,
        )

        file_path = context.project_path / relative_path

        for class_info in classes:
            code = extract_code(
                file_path,
                class_info["line"],
                class_info["end_line"],
            )

            results.append({
                "file": relative_path,
                "class": class_info,
                "code": code,
            })

    return results


def select_called_functions(
    context: RepositoryContext,
    selected_function: dict,
) -> list[dict]:
    resolved_imports = resolve_project_imports(context.project_path)

    results = []
    visited = set()
    pending = [selected_function]

    while pending:
        current = pending.pop(0)

        source_file = current["file"]
        function_info = current["function"]

        current_key = (
            source_file,
            function_info["name"],
            function_info.get("line"),
        )

        if current_key in visited:
            continue

        visited.add(current_key)

        calls = set(function_info.get("calls", []))

        if not calls:
            continue

        for item in resolved_imports:
            if item["source_file"] != source_file:
                continue

            if item["status"] != "resolved":
                continue

            if item["alias"] not in calls:
                continue

            target_file = item["target_file"]
            imported_name = item["imported_name"]

            if target_file is None:
                continue

            matches = select_function(context, imported_name)

            for match in matches:
                if match["file"] != target_file:
                    continue

                dependency = match["function"]

                dependency_key = (
                    match["file"],
                    dependency["name"],
                    dependency.get("line"),
                )

                if dependency_key in visited:
                    continue

                if any(
                    (
                        queued["file"],
                        queued["function"]["name"],
                        queued["function"].get("line"),
                    ) == dependency_key
                    for queued in pending
                ):
                    continue

                results.append(match)
                pending.append(match)

    return results



def test_select_called_functions_handles_circular_dependencies(tmp_path):
    from repopilot.context import RepositoryContext
    from repopilot.context_selector import (
        select_function,
        select_called_functions,
    )

    main_file = tmp_path / "main.py"
    helper_file = tmp_path / "helper.py"

    main_file.write_text(
        "from helper import helper_function\n"
        "\n"
        "def main_function():\n"
        "    helper_function()\n",
        encoding="utf-8",
    )

    helper_file.write_text(
        "from main import main_function\n"
        "\n"
        "def helper_function():\n"
        "    main_function()\n",
        encoding="utf-8",
    )

    context = RepositoryContext(
        project_path=tmp_path,
        analysis={
            "main.py": {
                "functions": [
                    {
                        "name": "main_function",
                        "line": 3,
                        "end_line": 4,
                        "calls": ["helper_function"],
                    }
                ],
                "classes": [],
            },
            "helper.py": {
                "functions": [
                    {
                        "name": "helper_function",
                        "line": 3,
                        "end_line": 4,
                        "calls": ["main_function"],
                    }
                ],
                "classes": [],
            },
        },
        dependencies={
            "main.py": ["helper.py"],
            "helper.py": ["main.py"],
        },
    )

    selected = select_function(context, "main_function")
    assert len(selected) == 1

    dependencies = select_called_functions(context, selected[0])

    assert len(dependencies) == 1
    assert dependencies[0]["function"]["name"] == "helper_function"
