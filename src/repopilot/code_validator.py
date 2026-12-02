import ast


def validate_python_code(code: str) -> bool:
    if not isinstance(code, str) or not code.strip():
        return False

    try:
        ast.parse(code)
    except SyntaxError:
        return False

    return True