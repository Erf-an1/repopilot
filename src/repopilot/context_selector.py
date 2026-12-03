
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
    """Find direct, transitive, imported, and inherited dependencies."""

    resolved_imports = resolve_project_imports(context.project_path)

    results = []
    visited = set()
    pending = [selected_function]

    def find_class(source_file, class_name):
        file_analysis = context.analysis.get(source_file, {})

        def search_classes(classes):
            for class_info in classes:
                if class_info["name"] == class_name:
                    return class_info

                found = search_classes(class_info.get("classes", []))
                if found is not None:
                    return found

            return None

        return search_classes(file_analysis.get("classes", []))

    def find_method_owner(source_file, function_info):
        file_analysis = context.analysis.get(source_file, {})

        def search_classes(classes):
            for class_info in classes:
                for method in class_info.get("methods", []):
                    if (
                        method.get("name") == function_info.get("name")
                        and method.get("line") == function_info.get("line")
                    ):
                        return class_info

                owner = search_classes(class_info.get("classes", []))
                if owner is not None:
                    return owner

            return None

        return search_classes(file_analysis.get("classes", []))

    def find_inherited_method(source_file, owner, method_name, checked=None):
        """Search for inherited methods across files recursively."""

        if checked is None:
            checked = set()

        if owner is None:
            return None

        owner_key = (source_file, owner["name"])

        if owner_key in checked:
            return None

        checked.add(owner_key)

        for base_name in owner.get("bases", []):
            parent_file = source_file
            parent_name = base_name

            # First, check whether the parent class is in the same file.
            parent = find_class(source_file, base_name)

            # If not, resolve the parent through imports.
            if parent is None:
                for item in resolved_imports:
                    if (
                        item["source_file"] != source_file
                        or item["status"] != "resolved"
                        or item["target_file"] is None
                    ):
                        continue

                    imported_name = item["imported_name"]
                    alias = item["alias"]
                    module = item["module"]

                    # Example:
                    # from base import BasePayment
                    if imported_name != module and base_name == alias:
                        parent_file = item["target_file"]
                        parent_name = imported_name
                        break

                    # Example:
                    # import base as b
                    # class Payment(b.BasePayment):
                    if imported_name == module:
                        prefix = alias + "."

                        if base_name.startswith(prefix):
                            parent_file = item["target_file"]
                            parent_name = base_name[len(prefix):]
                            break

                parent = find_class(parent_file, parent_name)

            if parent is None:
                continue

            # Check methods defined directly in the parent.
            for method in parent.get("methods", []):
                if method["name"] == method_name:
                    return {
                        "file": parent_file,
                        "function": method,
                        "code": extract_code(
                            context.project_path / parent_file,
                            method["line"],
                            method["end_line"],
                        ),
                    }

            # Continue searching through the parent's own ancestors.
            inherited = find_inherited_method(
                parent_file,
                parent,
                method_name,
                checked,
            )

            if inherited is not None:
                return inherited

        return None

    def enqueue_dependency(match):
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
        qualified_calls = set(function_info.get("qualified_calls", []))

        current_owner = find_method_owner(source_file, function_info)

        class_method_calls = {
            call.split(".", 1)[1]
            for call in qualified_calls
            if call.startswith(("self.", "cls."))
        }

        imported_names = set()
        imported_targets = []

        for item in resolved_imports:
            if item["source_file"] != source_file:
                continue

            if item["status"] != "resolved":
                continue

            target_file = item["target_file"]
            if target_file is None:
                continue

            imported_name = item["imported_name"]
            alias = item["alias"]
            target_functions = set()

            if imported_name != item["module"]:
                if alias in calls and alias not in class_method_calls:
                    imported_names.add(alias)
                    target_functions.add(imported_name)

            else:
                prefix = alias + "."

                for call in qualified_calls:
                    if call.startswith(prefix):
                        target_functions.add(call[len(prefix):])

            imported_targets.append((target_file, target_functions))

        # Resolve local and inherited class methods.
        for called_name in calls - imported_names:
            for match in select_function(context, called_name):
                if match["file"] != source_file:
                    continue

                if called_name in class_method_calls:
                    dependency_owner = find_method_owner(
                        match["file"],
                        match["function"],
                    )

                    if (
                        current_owner is None
                        or dependency_owner is not current_owner
                    ):
                        continue

                enqueue_dependency(match)

            # If the call is through self/cls and no local method
            # was found, search the parent classes.
            if (
                called_name in class_method_calls
                and current_owner is not None
            ):
                local_method_exists = any(
                    match["file"] == source_file
                    and find_method_owner(
                        match["file"],
                        match["function"],
                    ) is current_owner
                    for match in select_function(context, called_name)
                )

                if not local_method_exists:
                    inherited = find_inherited_method(
                        source_file,
                        current_owner,
                        called_name,
                    )

                    if inherited is not None:
                        enqueue_dependency(inherited)

        # Resolve imported dependencies.
        for target_file, target_functions in imported_targets:
            for target_name in target_functions:
                for match in select_function(context, target_name):
                    if match["file"] == target_file:
                        enqueue_dependency(match)

    return results
