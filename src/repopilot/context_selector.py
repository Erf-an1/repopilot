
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

    def find_inherited_method(
        source_file,
        owner,
        method_name,
        checked=None,
    ):
        if checked is None:
            checked = set()

        for base_reference in owner.get("bases", []):
            target_file = source_file
            base_class_name = base_reference

            # First, search for the parent class in the same file.
            base_class = find_class(source_file, base_reference)

            # If it is not in the same file, resolve its import.
            if base_class is None:
                for item in resolved_imports:
                    if (
                        item["source_file"] != source_file
                        or item["status"] != "resolved"
                        or item["target_file"] is None
                    ):
                        continue

                    imported_name = item["imported_name"]
                    alias = item["alias"]

                    # Example: from base import BasePayment as BP
                    if (
                        imported_name != item["module"]
                        and alias == base_reference
                    ):
                        target_file = item["target_file"]
                        base_class_name = imported_name
                        break

                    # Example: import base as b
                    # class Payment(b.BasePayment):
                    elif imported_name == item["module"]:
                        prefix = alias + "."

                        if base_reference.startswith(prefix):
                            target_file = item["target_file"]
                            base_class_name = base_reference[len(prefix):]
                            break

                base_class = find_class(
                    target_file,
                    base_class_name,
                )

            if base_class is None:
                continue

            class_key = (target_file, base_class_name)

            if class_key in checked:
                continue

            checked.add(class_key)

            # Check whether this parent class defines the method.
            for method in base_class.get("methods", []):
                if method["name"] == method_name:
                    for match in select_function(context, method_name):
                        if (
                            match["file"] == target_file
                            and match["function"].get("line") == method.get("line")
                        ):
                            return match

            # Continue searching through the parent's own ancestors.
            inherited = find_inherited_method(
                target_file,
                base_class,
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


def select_calling_functions(
    context: RepositoryContext,
    selected_function: dict,
) -> list[dict]:
    """Find functions and methods that directly call a selected function."""

    target_file = selected_function["file"]
    target_function = selected_function["function"]
    target_name = target_function["name"]

    resolved_imports = resolve_project_imports(context.project_path)

    results = []
    seen = set()

    def inspect_functions(functions, source_file, owner=None):
        # Collect imports that resolve to the selected target.
        imported_aliases = set()
        module_aliases = set()

        for item in resolved_imports:
            if (
                item["source_file"] != source_file
                or item["status"] != "resolved"
                or item["target_file"] != target_file
            ):
                continue

            imported_name = item["imported_name"]
            alias = item["alias"]

            if imported_name == item["module"]:
                module_aliases.add(alias)
            elif imported_name == target_name:
                imported_aliases.add(alias)

        for function_info in functions:
            calls = set(function_info.get("calls", []))
            qualified_calls = set(
                function_info.get("qualified_calls", [])
            )

            is_caller = False

            # Direct call inside the target file.
            if source_file == target_file and target_name in calls:
                is_caller = True

            # from module import target [as alias]
            if calls & imported_aliases:
                is_caller = True

            # import module [as alias]
            for alias in module_aliases:
                if any(
                    call.startswith(alias + ".")
                    and call.split(".")[-1] == target_name
                    for call in qualified_calls
                ):
                    is_caller = True
                    break

            if is_caller:
                key = (
                    source_file,
                    function_info.get("name"),
                    function_info.get("line"),
                )

                if key not in seen:
                    seen.add(key)

                    match = {
                        "file": source_file,
                        "function": function_info,
                        "code": extract_code(
                            context.project_path / source_file,
                            function_info["line"],
                            function_info["end_line"],
                        ),
                    }

                    if owner is not None:
                        match["class"] = owner

                    results.append(match)

            inspect_functions(
                function_info.get("functions", []),
                source_file,
                owner,
            )

    for source_file, file_analysis in context.analysis.items():
        inspect_functions(
            file_analysis.get("functions", []),
            source_file,
        )

        def inspect_classes(classes):
            for class_info in classes:
                inspect_functions(
                    class_info.get("methods", []),
                    source_file,
                    class_info,
                )

                inspect_classes(class_info.get("classes", []))

        inspect_classes(file_analysis.get("classes", []))

    return results
