
import ast
from pathlib import Path


class _CallVisitor(ast.NodeVisitor):
    """Collect function calls without entering nested scopes."""

    def __init__(self):
        self.calls = []

    def visit_Call(self, node: ast.Call):
        if isinstance(node.func, ast.Name):
            self.calls.append(node.func.id)

        elif isinstance(node.func, ast.Attribute):
            self.calls.append(node.func.attr)

        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef):
        # Do not enter nested functions.
        pass

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        # Do not enter nested async functions.
        pass

    def visit_ClassDef(self, node: ast.ClassDef):
        # Do not enter nested classes.
        pass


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

    return {
        "name": node.name,
        "line": node.lineno,
        "parameters": parameters,
        "calls": call_visitor.calls,
        "functions": functions,
        "classes": classes,
    }


def _analyze_class(node: ast.ClassDef) -> dict:
    methods = []
    classes = []

    for item in node.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            methods.append(_analyze_function(item))

        elif isinstance(item, ast.ClassDef):
            classes.append(_analyze_class(item))

    return {
        "name": node.name,
        "line": node.lineno,
        "methods": methods,
        "classes": classes,
    }


def analyze_python_file(file_path: str | Path) -> dict:
    source_code = Path(file_path).read_text(encoding="utf-8")

    tree = ast.parse(source_code)

    functions = []
    classes = []

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(_analyze_function(node))

        elif isinstance(node, ast.ClassDef):
            classes.append(_analyze_class(node))

    return {
        "functions": functions,
        "classes": classes,
    }
