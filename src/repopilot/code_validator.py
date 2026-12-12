
import ast
import textwrap


def validate_python_code(code: str) -> bool:
    if not isinstance(code, str) or not code.strip():
        return False

    try:
        ast.parse(textwrap.dedent(code))
    except SyntaxError:
        return False

    return True


def validate_target_structure(
    original_code: str,
    modified_code: str,
) -> bool:
    """Ensure the target definition keeps its original name and type."""

    if (
        not isinstance(original_code, str)
        or not original_code.strip()
        or not isinstance(modified_code, str)
        or not modified_code.strip()
    ):
        return False

    try:
        original_tree = ast.parse(textwrap.dedent(original_code))
        modified_tree = ast.parse(textwrap.dedent(modified_code))
    except SyntaxError:
        return False

    target_types = (
        ast.FunctionDef,
        ast.AsyncFunctionDef,
        ast.ClassDef,
    )

    original_targets = [
        node for node in original_tree.body
        if isinstance(node, target_types)
    ]

    modified_targets = [
        node for node in modified_tree.body
        if isinstance(node, target_types)
    ]

    if len(original_targets) != 1 or len(modified_targets) != 1:
        return False

    original_target = original_targets[0]
    modified_target = modified_targets[0]

    return (
        type(original_target) is type(modified_target)
        and original_target.name == modified_target.name
    )
