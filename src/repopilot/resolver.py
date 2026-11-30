import ast
import importlib.util
import sys
from pathlib import Path


class _ImportVisitor(ast.NodeVisitor):
    """Collect imports together with their enclosing scope."""

    def __init__(self):
        self.scope_stack = []
        self.imports = []

    def visit_FunctionDef(self, node):
        self.scope_stack.append(f"function: {node.name}")
        self.generic_visit(node)
        self.scope_stack.pop()

    def visit_AsyncFunctionDef(self, node):
        self.scope_stack.append(f"function: {node.name}")
        self.generic_visit(node)
        self.scope_stack.pop()

    def visit_ClassDef(self, node):
        self.scope_stack.append(f"class: {node.name}")
        self.generic_visit(node)
        self.scope_stack.pop()

    def visit_Import(self, node):
        scope = " > ".join(self.scope_stack) or "module"
        self.imports.append((node, scope))

    def visit_ImportFrom(self, node):
        scope = " > ".join(self.scope_stack) or "module"
        self.imports.append((node, scope))


def _get_module_file(
    project_path: Path,
    module_name: str,
) -> Path | None:
    if not module_name:
        return None

    module_parts = module_name.split(".")

    module_file = project_path.joinpath(
        *module_parts
    ).with_suffix(".py")

    package_file = project_path.joinpath(
        *module_parts,
        "__init__.py",
    )

    if module_file.is_file():
        return module_file

    if package_file.is_file():
        return package_file

    return None


def _resolve_relative_import(
    project: Path,
    source_file: Path,
    node: ast.ImportFrom,
    imported_name: str,
) -> tuple[str, Path | None, bool] | None:
    current = source_file.parent
    package_parts = []

    while current != project:
        if not (current / "__init__.py").is_file():
            break

        package_parts.insert(0, current.name)
        current = current.parent

    if node.level - 1 > len(package_parts):
        return None

    base_parts = package_parts[:len(package_parts) - node.level + 1]

    if node.module:
        module_parts = node.module.split(".")
        module_name = ".".join(base_parts + module_parts)

        return (
            module_name,
            _get_module_file(project, module_name),
            False,
        )

    module_name = ".".join(base_parts + [imported_name])
    target_file = _get_module_file(project, module_name)

    if target_file is not None:
        return module_name, target_file, True

    package_name = ".".join(base_parts)

    return (
        package_name,
        _get_module_file(project, package_name),
        False,
    )


def _is_external_module(module_name: str) -> bool:
    root_name = module_name.split(".")[0]

    if (
        root_name in sys.stdlib_module_names
        or root_name in sys.builtin_module_names
    ):
        return True

    try:
        return importlib.util.find_spec(root_name) is not None
    except (ModuleNotFoundError, ValueError):
        return False


def _get_defined_names(file_path: Path) -> set[str]:
    source_code = file_path.read_text(encoding="utf-8")

    try:
        tree = ast.parse(source_code)
    except SyntaxError:
        return set()

    defined_names = set()

    for node in tree.body:
        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
        ):
            defined_names.add(node.name)

    return defined_names


def _create_result(
    project: Path,
    source_file: Path,
    module: str,
    imported_name: str,
    alias: str,
    target_file: Path | None,
    status: str,
    include_location: bool = False,
    line: int | None = None,
    scope: str | None = None,
) -> dict:
    result = {
        "source_file": source_file.relative_to(project).as_posix(),
        "module": module,
        "imported_name": imported_name,
        "alias": alias,
        "target_file": (
            target_file.relative_to(project).as_posix()
            if target_file is not None
            else None
        ),
        "status": status,
    }

    if include_location:
        result["line"] = line
        result["scope"] = scope

    return result


def resolve_project_imports(
    project_path: str | Path,
    include_location: bool = False,
) -> list[dict]:
    project = Path(project_path)

    if not project.exists():
        raise FileNotFoundError("Project does not exist")

    if not project.is_dir():
        raise NotADirectoryError("Path is not a directory")

    results = []

    ignored_dirs = {
        ".venv",
        "venv",
        ".git",
        "__pycache__",
    }

    for file_path in sorted(project.rglob("*.py")):
        if any(
            part in ignored_dirs
            for part in file_path.relative_to(project).parts
        ):
            continue

        source_code = file_path.read_text(encoding="utf-8")

        try:
            tree = ast.parse(source_code)
        except SyntaxError:
            continue

        visitor = _ImportVisitor()
        visitor.visit(tree)

        for node, scope in visitor.imports:

            if isinstance(node, ast.ImportFrom):
                for alias in node.names:

                    if node.level > 0:
                        relative_result = _resolve_relative_import(
                            project,
                            file_path,
                            node,
                            alias.name,
                        )

                        if relative_result is None:
                            module = ""
                            target_file = None
                            is_module_import = False
                        else:
                            (
                                module,
                                target_file,
                                is_module_import,
                            ) = relative_result

                    else:
                        if not node.module:
                            continue

                        module = node.module
                        target_file = _get_module_file(
                            project,
                            module,
                        )
                        is_module_import = False

                    if (
                        target_file is not None
                        and not is_module_import
                        and alias.name not in _get_defined_names(target_file)
                    ):
                        submodule_name = f"{module}.{alias.name}"

                        submodule_file = _get_module_file(
                            project,
                            submodule_name,
                        )

                        if submodule_file is not None:
                            module = submodule_name
                            target_file = submodule_file
                            is_module_import = True

                    if target_file is None:
                        status = (
                            "external"
                            if module and _is_external_module(module)
                            else "module_not_found"
                        )

                    elif is_module_import:
                        status = "resolved"

                    elif alias.name in _get_defined_names(target_file):
                        status = "resolved"

                    else:
                        status = "symbol_not_found"

                    results.append(
                        _create_result(
                            project,
                            file_path,
                            module,
                            alias.name,
                            alias.asname or alias.name,
                            target_file,
                            status,
                            include_location,
                            node.lineno,
                            scope,
                        )
                    )

            elif isinstance(node, ast.Import):
                for alias in node.names:
                    module = alias.name

                    target_file = _get_module_file(
                        project,
                        module,
                    )

                    if target_file is not None:
                        status = "resolved"
                    elif _is_external_module(module):
                        status = "external"
                    else:
                        status = "module_not_found"

                    results.append(
                        _create_result(
                            project,
                            file_path,
                            module,
                            module,
                            alias.asname or module,
                            target_file,
                            status,
                            include_location,
                            node.lineno,
                            scope,
                        )
                    )

    return results
