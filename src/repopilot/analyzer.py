
import ast
from pathlib import Path


class _CallVisitor(ast.NodeVisitor):
    """Collect function calls without entering nested scopes."""

    def __init__(self):
        self.calls = []
        self.qualified_calls = []

    def visit_Call(self, node: ast.Call):
        if isinstance(node.func, ast.Name):
            self.calls.append(node.func.id)

        elif isinstance(node.func, ast.Attribute):
            self.calls.append(node.func.attr)
            self.qualified_calls.append(ast.unparse(node.func))

        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef):
        pass

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        pass

    def visit_ClassDef(self, node: ast.ClassDef):
        pass


def _analyze_import(node: ast.Import | ast.ImportFrom) -> dict:
    if isinstance(node, ast.Import):
        module = None
        names = [
            alias.asname or alias.name
            for alias in node.names
        ]

        if len(node.names) == 1:
            module = node.names[0].name
        else:
            module = ", ".join(
                alias.name for alias in node.names
            )

    else:
        module = node.module or ""
        names = [
            alias.asname or alias.name
            for alias in node.names
        ]

    return {
        "module": module,
        "names": names,
        "line": node.lineno,
    }


def _analyze_function(
    node: ast.FunctionDef | ast.AsyncFunctionDef
) -> dict:
    parameters = [
        arg.arg
        for arg in node.args.args
    ]

    call_visitor = _CallVisitor()

    for statement in node.body:
        call_visitor.visit(statement)

    functions = []
    classes = []

    for item in node.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(_analyze_function(item))

        elif isinstance(item, ast.ClassDef):
            classes.append(_analyze_class(item))

    result = {
        "name": node.name,
        "line": node.lineno,
        "end_line": node.end_lineno,
        "parameters": parameters,
        "calls": call_visitor.calls,
        "functions": functions,
        "classes": classes,
    }

    # Preserve the old output structure when there are no
    # qualified calls.
    if call_visitor.qualified_calls:
        result["qualified_calls"] = call_visitor.qualified_calls

    return result


def _analyze_class(node: ast.ClassDef) -> dict:
    methods = []
    classes = []

    for item in node.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            methods.append(_analyze_function(item))

        elif isinstance(item, ast.ClassDef):
            classes.append(_analyze_class(item))

    bases = []

    for base in node.bases:
        if isinstance(base, ast.Name):
            bases.append(base.id)

        elif isinstance(base, ast.Attribute):
            bases.append(ast.unparse(base))

    result = {
        "name": node.name,
        "line": node.lineno,
        "end_line": node.end_lineno,
        "methods": methods,
        "classes": classes,
    }

    if bases:
        result["bases"] = bases

    return result


def analyze_python_file(file_path: str | Path) -> dict:
    source_code = Path(file_path).read_text(encoding="utf-8")

    tree = ast.parse(source_code)

    imports = []
    functions = []
    classes = []

    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            imports.append(_analyze_import(node))

        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(_analyze_function(node))

        elif isinstance(node, ast.ClassDef):
            classes.append(_analyze_class(node))

    return {
        "imports": imports,
        "functions": functions,
        "classes": classes,
    }
