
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
    """Find direct and transitive project functions called by a function."""
    resolved_imports = resolve_project_imports(context.project_path)

    results = []
    visited = set()
    pending = [selected_function]

    def enqueue_dependency(match: dict) -> None:
        dependency = match["function"]
        dependency_key = (
            match["file"],
            dependency["name"],
            dependency.get("line"),
        )

        if dependency_key in visited:
            return

        if any(
            (
                queued["file"],
                queued["function"]["name"],
                queued["function"].get("line"),
            ) == dependency_key
            for queued in pending
        ):
            return

        results.append(match)
        pending.append(match)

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
        qualified_calls = set(
            function_info.get("qualified_calls", [])
        )

        # Find imports used by the current function.
        imported_names = set()
        imported_modules = {}

        for item in resolved_imports:
            if (
                item["source_file"] != source_file
                or item["status"] != "resolved"
                or item["target_file"] is None
            ):
                continue

            imported_name = item["imported_name"]
            alias = item["alias"]

            # from module import function
            if imported_name != item["module"]:
                if alias in calls:
                    imported_names.add(alias)

                    matches = select_function(
                        context,
                        imported_name,
                    )

                    for match in matches:
                        if match["file"] == item["target_file"]:
                            enqueue_dependency(match)

            # import module as alias
            else:
                imported_modules[alias] = item["target_file"]

        # Resolve module-qualified calls.
        for call in qualified_calls:
            if "." not in call:
                continue

            module_alias, function_name = call.split(".", 1)
            target_file = imported_modules.get(module_alias)

            if target_file is None:
                continue

            for match in select_function(context, function_name):
                if match["file"] == target_file:
                    enqueue_dependency(match)

        # Resolve local functions only when they are not imported.
        for called_name in calls - imported_names:
            for match in select_function(context, called_name):
                if match["file"] == source_file:
                    enqueue_dependency(match)

    return results

