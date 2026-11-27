
import ast
from pathlib import Path


def _analyze_function(
    node: ast.FunctionDef | ast.AsyncFunctionDef
) -> dict:
    parameters = [
        arg.arg
        for arg in node.args.args
    ]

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
